"""RestroAI backend — FastAPI.

Endpoints
  GET  /api/health
  GET  /api/menu?restaurant=spice-garden
  GET  /api/orders?restaurant=spice-garden&status=new   (dashboard live board)
  POST /api/orders                                        (website/agent create order)
  PATCH /api/orders/{code}/status                         (kitchen moves order)
  POST /api/agent/chat                                    (Riya: stateless turn)
  GET  /api/stats?restaurant=spice-garden                 (dashboard KPIs)
  POST /api/voice/exotel                                  (phone webhook — Phase 3 later)

Run:  uvicorn main:app --reload --port 8000
Needs DATABASE_URL (Neon). Without it, /api/agent/chat still works (stateless),
but order/menu endpoints return 503.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import random
import re
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import asyncio

import anyio
import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import delete, select, update

import agent as agent_mod
import db

SEED = json.loads((Path(__file__).parent / "menu_seed.json").read_text(encoding="utf-8"))
# in-memory menu used by the stateless agent endpoint (no DB round-trip needed to parse)
MENU_CACHE = SEED["items"]
R = SEED["restaurant"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    if db.engine is not None:
        await db.init_models()
        await seed_if_empty()
    yield


app = FastAPI(title="RestroAI API", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def _need_db():
    if db.SessionLocal is None:
        raise HTTPException(503, "DATABASE_URL not configured")


# ---- shared auth helpers ----
AUTH_SECRET = os.getenv("AUTH_SECRET", "restro-ai-dev-secret-change-me")


def _hash_pw(pw: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


def _verify_pw(pw: str, stored: str) -> bool:
    try:
        salt, h = stored.split("$", 1)
    except ValueError:
        return False
    calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()
    return hmac.compare_digest(calc, h)


def _admin_token(username: str) -> str:
    msg = "admin|" + username
    sig = hmac.new(AUTH_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:24]
    return base64.urlsafe_b64encode(f"{msg}|{sig}".encode()).decode()


async def require_admin(x_admin_token: str = Header(None)):
    """Guards every /api/admin/* data endpoint. Token issued by /api/admin/login."""
    if not x_admin_token:
        raise HTTPException(401, "admin authentication required")
    try:
        raw = base64.urlsafe_b64decode(x_admin_token.encode()).decode()
        _, username, sig = raw.split("|")
    except Exception:
        raise HTTPException(401, "invalid admin token")
    expect = hmac.new(AUTH_SECRET.encode(), ("admin|" + username).encode(), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(sig, expect):
        raise HTTPException(401, "invalid admin token")
    return username


def _decode_owner_token(tok: str):
    """Decode + verify an owner token. Returns {'email','slug'} or raises 401."""
    tok = (tok or "").removeprefix("Bearer ").strip()
    if not tok:
        raise HTTPException(401, "login required")
    try:
        raw = base64.urlsafe_b64decode(tok.encode()).decode()
        email, slug, sig = raw.split("|")
    except Exception:
        raise HTTPException(401, "invalid session")
    expect = hmac.new(AUTH_SECRET.encode(), f"{email}|{slug}".encode(), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(sig, expect):
        raise HTTPException(401, "invalid session")
    return {"email": email, "slug": slug}


async def require_owner(authorization: str = Header(None)):
    """Guards owner-scoped endpoints. Accepts the owner token as 'Bearer <token>' or bare."""
    return _decode_owner_token(authorization)


async def seed_if_empty() -> None:
    async with db.SessionLocal() as s:
        existing = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == R["slug"]))).scalar_one_or_none()
        if existing:
            return
        rest = db.Restaurant(slug=R["slug"], name=R["name"], city=R["city"], gst_rate=R["gst_rate"],
                             delivery_fee=R["delivery_fee"], free_delivery_above=R["free_delivery_above"])
        s.add(rest)
        await s.flush()
        for m in SEED["items"]:
            s.add(db.MenuItem(restaurant_id=rest.id, id=m["id"], name_en=m["name_en"], name_hi=m["name_hi"],
                              name_gu=m["name_gu"], price=m["price"], veg=m["veg"], jain=m.get("jain", False),
                              category=m["category"], emoji=m["emoji"], sold30d=m["sold30d"]))
        await s.commit()


# Per-tenant menu + config, cached. Any restaurant's widget/agent resolves through here;
# falls back to the default demo menu when the slug or DB is unavailable.
_MENU_BY_SLUG: dict = {}


async def menu_for(slug: str):
    if slug in _MENU_BY_SLUG:
        return _MENU_BY_SLUG[slug]
    if db.SessionLocal is None:
        return MENU_CACHE, R
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
        if not rest:
            return MENU_CACHE, R
        rows = (await s.execute(select(db.MenuItem).where(
            db.MenuItem.restaurant_id == rest.id, db.MenuItem.available == True))).scalars().all()  # noqa: E712
        items = [{"id": m.id, "name_en": m.name_en, "name_hi": m.name_hi, "name_gu": m.name_gu,
                  "price": m.price, "veg": m.veg, "jain": m.jain, "category": m.category,
                  "emoji": m.emoji, "sold30d": m.sold30d, "cost": m.cost} for m in rows]
        cfg = {"slug": rest.slug, "name": rest.name, "city": rest.city, "gst_rate": rest.gst_rate,
               "delivery_fee": rest.delivery_fee, "free_delivery_above": rest.free_delivery_above}
        result = (items or MENU_CACHE, cfg)
        _MENU_BY_SLUG[slug] = result
        return result


# ---------- schemas ----------
class CartLine(BaseModel):
    kind: str = "item"
    id: str
    qty: int = 1
    boost: str | None = None
    price: int | None = None


class ChatIn(BaseModel):
    message: str
    lang: str = "en"
    restaurant: str = "spice-garden"
    cart: list[CartLine] = []
    awaiting: str | None = None
    pending_combo: str | None = None
    pending_boost: str | None = None
    pending_price: int | None = None
    address: str | None = None


class OrderIn(BaseModel):
    restaurant: str = "spice-garden"
    customer_name: str = ""
    customer_phone: str = ""
    address: str = ""
    order_type: str = "delivery"
    source: str = "website"
    lang: str = "en"
    lines: list[CartLine]


class StatusIn(BaseModel):
    status: str


class RestaurantIn(BaseModel):
    name: str
    city: str = ""
    slug: str | None = None
    seed_menu: bool = False  # tenants start empty; import the real menu


# ---------- routes ----------
@app.get("/api/health")
async def health():
    return {"ok": True, "db": db.engine is not None, "llm": bool(os.getenv("GEMINI_API_KEY"))}


@app.get("/api/menu")
async def menu(restaurant: str = "spice-garden"):
    if db.SessionLocal is None:
        return {"restaurant": R, "items": MENU_CACHE}
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == restaurant))).scalar_one_or_none()
        if not rest:
            raise HTTPException(404, "restaurant not found")
        rows = (await s.execute(select(db.MenuItem).where(db.MenuItem.restaurant_id == rest.id))).scalars().all()
        items = [{"id": m.id, "name_en": m.name_en, "name_hi": m.name_hi, "name_gu": m.name_gu,
                  "price": m.price, "veg": m.veg, "jain": m.jain, "category": m.category,
                  "emoji": m.emoji, "sold30d": m.sold30d, "available": m.available, "cost": m.cost} for m in rows]
        ent = await _entitlement_for(s, rest)
        return {"restaurant": {"slug": rest.slug, "name": rest.name, "city": rest.city,
                               "gst_rate": rest.gst_rate, "delivery_fee": rest.delivery_fee,
                               "free_delivery_above": rest.free_delivery_above},
                "ordering_enabled": ent["ordering"], "items": items}


def _now_ist_hour() -> int:
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).hour


async def _load_combo_stats(slug: str) -> dict:
    """Bandit memory for this restaurant: {(ctx, boost_id): (offers, accepts)}."""
    if db.SessionLocal is None:
        return {}
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
        if not rest:
            return {}
        rows = (await s.execute(select(db.ComboStat).where(db.ComboStat.restaurant_id == rest.id))).scalars().all()
        return {(r.ctx, r.boost_id): (r.offers, r.accepts) for r in rows}


async def _record_combo(slug: str, items, ev: dict, now_hour: int) -> None:
    """Persist a bandit event: offer -> +1 offers, accept -> +1 accepts (reject just leaves the offer counted)."""
    if db.SessionLocal is None or ev.get("kind") not in ("offer", "accept"):
        return
    by_id = {m["id"]: m for m in items}
    hero = by_id.get(ev.get("hero"))
    boost_id = ev.get("boost")
    if not hero or not boost_id:
        return
    ctx = agent_mod.combo_ctx(hero["category"], now_hour)
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
        if not rest:
            return
        row = (await s.execute(select(db.ComboStat).where(
            db.ComboStat.restaurant_id == rest.id, db.ComboStat.ctx == ctx,
            db.ComboStat.boost_id == boost_id))).scalar_one_or_none()
        if not row:
            row = db.ComboStat(restaurant_id=rest.id, ctx=ctx, boost_id=boost_id, offers=0, accepts=0)
            s.add(row)
            await s.flush()
        if ev["kind"] == "offer":
            row.offers += 1
        else:  # accept
            row.accepts += 1
        await s.commit()


@app.post("/api/agent/chat")
async def agent_chat(body: ChatIn):
    """One conversational turn, scoped to body.restaurant. Stateless: client echoes cart + context each turn."""
    items, cfg = await menu_for(body.restaurant)
    cart = [l.model_dump(exclude_none=True) for l in body.cart]
    ctx = {"awaiting": body.awaiting, "pending_combo": body.pending_combo,
           "pending_boost": body.pending_boost, "pending_price": body.pending_price, "address": body.address}
    now_hour = _now_ist_hour()
    stats = await _load_combo_stats(body.restaurant)
    out = agent_mod.respond(body.message, body.lang, items, cart, ctx, stats=stats, now_hour=now_hour)
    ev = out.get("combo_event")
    if ev:
        try:
            await _record_combo(body.restaurant, items, ev, now_hour)
        except Exception:
            pass  # learning is best-effort; never block an order on it
    bill = agent_mod.price_cart(out["cart"], items, cfg["gst_rate"], cfg["delivery_fee"], cfg["free_delivery_above"])
    placed = None
    reply = out["reply"]
    if out.get("done"):
        placed = await _place_order_from_cart(out["cart"], body.restaurant, body.lang, items, cfg, body.address or "")
        if placed.get("blocked"):
            placed = None
            reply = ORDERING_PAUSED_MSG
        else:
            lang = body.lang if body.lang in agent_mod.CONFIRMED else "en"
            reply = agent_mod.CONFIRMED[lang].format(total=placed["total"], code=placed["code"])
    return {
        "reply": reply,
        "cart": out["cart"],
        "bill": bill,
        "awaiting": out.get("awaiting"),
        "pending_combo": out.get("pending_combo"),
        "pending_boost": out.get("pending_boost"),
        "pending_price": out.get("pending_price"),
        "address": out.get("address", body.address),
        "order": placed,
    }


# ---------- real-time order notifications (SSE push + WhatsApp) ----------
_subscribers: dict[int, set] = {}  # restaurant_id -> set[asyncio.Queue]


def _subscribe(rid: int):
    q: "asyncio.Queue" = asyncio.Queue(maxsize=50)
    _subscribers.setdefault(rid, set()).add(q)
    return q


def _unsubscribe(rid: int, q):
    subs = _subscribers.get(rid)
    if subs:
        subs.discard(q)
        if not subs:
            _subscribers.pop(rid, None)


def _publish(rid: int, payload: dict):
    for q in list(_subscribers.get(rid, ())):
        try:
            q.put_nowait(payload)
        except Exception:
            pass  # queue full / closed — the stream will catch up on its next poll fallback


async def _send_whatsapp(phone: str, apikey: str, text: str):
    """Fire a CallMeBot WhatsApp message (best-effort; never blocks order creation)."""
    if not phone or not apikey:
        return
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            await c.get("https://api.callmebot.com/whatsapp.php",
                        params={"phone": phone, "apikey": apikey, "text": text})
    except Exception:
        pass  # alerting must never break the order flow


def _order_blurb(payload: dict) -> str:
    items = ", ".join(f'{i["qty"]}x {i["name"]}' for i in payload.get("items", [])) or "—"
    return (f'🔔 New order #{payload["code"]} · {payload.get("rname","")}\n'
            f'{items}\n'
            f'Total ₹{payload["total"]} · {payload.get("type","")}'
            + (f' · {payload["customer"]}' if payload.get("customer") else ""))


async def _notify_new_order(rid: int, rname: str, wa_phone: str, wa_apikey: str, payload: dict):
    """Push to live dashboards (SSE) and ping the owner on WhatsApp."""
    payload.setdefault("rname", rname)
    _publish(rid, payload)
    await _send_whatsapp(wa_phone, wa_apikey, _order_blurb(payload))


def _cart_items_summary(cart, by_id) -> list:
    out = []
    for c in cart:
        if c.get("kind") == "combo":
            out.append({"name": f'{by_id[c["id"]]["name_en"]} + {by_id[c["boost"]]["name_en"]}', "qty": c.get("qty", 1)})
        else:
            out.append({"name": by_id[c["id"]]["name_en"], "qty": c.get("qty", 1)})
    return out


async def _place_order_from_cart(cart, slug: str, lang: str, items, cfg, address: str):
    code = "RA" + str(random.randint(100000, 999999))
    bill = agent_mod.price_cart(cart, items, cfg["gst_rate"], cfg["delivery_fee"], cfg["free_delivery_above"])
    if db.SessionLocal is None:
        return {"code": code, **bill, "persisted": False}
    by_id = {m["id"]: m for m in items}
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
        if not rest:
            return {"code": code, **bill, "persisted": False}
        if not (await _entitlement_for(s, rest))["ordering"]:
            return {"blocked": True}
        order = db.Order(code=code, restaurant_id=rest.id, address=address, source="ai-call", lang=lang,
                         subtotal=bill["subtotal"], gst=bill["gst"], delivery=bill["delivery"], total=bill["total"])
        s.add(order)
        await s.flush()
        for c in cart:
            if c.get("kind") == "combo":
                name = f'{by_id[c["id"]]["name_en"]} + {by_id[c["boost"]]["name_en"]}'
                s.add(db.OrderItem(order_id=order.id, item_id=c["id"], name=name,
                                   unit_price=c["price"], qty=c["qty"], is_combo=True))
            else:
                m = by_id[c["id"]]
                s.add(db.OrderItem(order_id=order.id, item_id=c["id"], name=m["name_en"],
                                   unit_price=m["price"], qty=c["qty"]))
        await s.commit()
        _notif = (rest.id, rest.name, rest.wa_phone, rest.wa_apikey,
                  {"code": code, "total": bill["total"], "type": "delivery",
                   "source": "ai-call", "items": _cart_items_summary(cart, by_id)})
    await _notify_new_order(*_notif)
    return {"code": code, **bill, "persisted": True}


@app.post("/api/orders")
async def create_order(body: OrderIn):
    _need_db()
    items, cfg = await menu_for(body.restaurant)
    by_id = {m["id"]: m for m in items}
    cart = [l.model_dump(exclude_none=True) for l in body.lines]
    bill = agent_mod.price_cart(cart, items, cfg["gst_rate"], cfg["delivery_fee"], cfg["free_delivery_above"])
    code = "RA" + str(random.randint(100000, 999999))
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == body.restaurant))).scalar_one_or_none()
        if not rest:
            raise HTTPException(404, "restaurant not found")
        if not (await _entitlement_for(s, rest))["ordering"]:
            raise HTTPException(402, ORDERING_PAUSED_MSG)
        order = db.Order(code=code, restaurant_id=rest.id, customer_name=body.customer_name,
                         customer_phone=body.customer_phone, address=body.address, order_type=body.order_type,
                         source=body.source, lang=body.lang, subtotal=bill["subtotal"], gst=bill["gst"],
                         delivery=bill["delivery"], total=bill["total"])
        s.add(order)
        await s.flush()
        for c in cart:
            if c.get("kind") == "combo":
                name = f'{by_id[c["id"]]["name_en"]} + {by_id[c["boost"]]["name_en"]}'
                s.add(db.OrderItem(order_id=order.id, item_id=c["id"], name=name, unit_price=c["price"],
                                   qty=c["qty"], is_combo=True))
            else:
                m = by_id[c["id"]]
                s.add(db.OrderItem(order_id=order.id, item_id=c["id"], name=m["name_en"],
                                   unit_price=m["price"], qty=c["qty"]))
        await s.commit()
        _notif = (rest.id, rest.name, rest.wa_phone, rest.wa_apikey,
                  {"code": code, "total": bill["total"], "type": body.order_type,
                   "source": body.source, "customer": body.customer_name,
                   "items": _cart_items_summary(cart, by_id)})
    await _notify_new_order(*_notif)
    return {"code": code, **bill}


@app.get("/api/orders")
async def list_orders(status: str | None = None, limit: int = Query(50, le=200), owner=Depends(require_owner)):
    """Owner-only: lists orders for the logged-in restaurant (scoped by token, not a query param)."""
    _need_db()
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        q = select(db.Order).where(db.Order.restaurant_id == rest.id)
        if status:
            q = q.where(db.Order.status == status)
        q = q.order_by(db.Order.created_at.desc()).limit(limit)
        orders = (await s.execute(q)).scalars().all()
        result = []
        for o in orders:
            lines = (await s.execute(select(db.OrderItem).where(db.OrderItem.order_id == o.id))).scalars().all()
            result.append({"code": o.code, "status": o.status, "source": o.source, "type": o.order_type,
                           "customer": o.customer_name, "total": o.total, "created_at": o.created_at.isoformat(),
                           "items": [{"name": li.name, "qty": li.qty, "combo": li.is_combo} for li in lines]})
        return {"orders": result}


@app.patch("/api/orders/{code}/status")
async def set_status(code: str, body: StatusIn, owner=Depends(require_owner)):
    """Owner-only: can only move orders that belong to the logged-in restaurant."""
    _need_db()
    if body.status not in ("new", "preparing", "ready", "done", "rejected"):
        raise HTTPException(400, "invalid status")
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        res = await s.execute(update(db.Order).where(
            db.Order.code == code, db.Order.restaurant_id == rest.id).values(status=body.status))
        await s.commit()
        if res.rowcount == 0:
            raise HTTPException(404, "order not found")
    return {"code": code, "status": body.status}


# ---------- order import (past/offline orders) + manual quick-entry ----------
_IST = timezone(timedelta(hours=5, minutes=30))


def _parse_date(tok: str):
    """YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY -> tz-aware IST datetime (noon). None if unparseable."""
    tok = tok.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%y", "%d-%m-%y"):
        try:
            d = datetime.strptime(tok, fmt)
            return d.replace(hour=12, minute=0, tzinfo=_IST)
        except ValueError:
            continue
    return None


def _parse_order_items(blob: str) -> list[dict]:
    """'Paneer Tikka x2; Butter Naan x3' -> [{name, qty}, ...]. Separators ; or |."""
    out = []
    for chunk in re.split(r"[;|]", blob):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.search(r"(.+?)\s*[x×*]\s*(\d{1,3})\s*$", chunk, re.I)
        if m:
            out.append({"name": m.group(1).strip(), "qty": int(m.group(2))})
        else:
            out.append({"name": chunk, "qty": 1})
    return out


def _parse_orders_text(text: str) -> list[dict]:
    """Tolerant parser for pasted/CSV order history. One order per line.
    Preferred:  date | items | total   e.g.  2026-11-28 | Paneer Tikka x2; Naan x3 | 520
    Also ok:    date, total            e.g.  2026-11-28, 4200   (revenue-only, no items)
    Items use ; to separate dishes and xN for quantity.
    """
    out = []
    for raw in text.splitlines():
        line = raw.strip().strip("|").strip()
        if not line:
            continue
        low = line.lower().split(",")[0].split("|")[0].split("\t")[0].strip()
        if low in ("date", "order date", "day"):
            continue  # header
        # split into up to 3 fields on | or tab (commas kept — item lists use ;)
        parts = [p.strip() for p in re.split(r"[|\t]", line)]
        when = total = None
        items_blob = ""

        def _is_num_only(x):
            return _num(x) is not None and not re.search(r"[a-z]", x, re.I)

        if len(parts) >= 3:
            when = _parse_date(parts[0])
            items_blob = parts[1] if when else parts[0]   # no leading date -> items first
            total = _num(parts[-1]) if _is_num_only(parts[-1]) else None
        elif len(parts) == 2:
            d0 = _parse_date(parts[0])
            if d0:                                          # date | (items or total)
                when = d0
                if _is_num_only(parts[1]):
                    total = _num(parts[1])                  # date | total
                else:
                    items_blob = parts[1]                   # date | items
            else:                                           # items | total  (no date)
                items_blob = parts[0]
                if _is_num_only(parts[1]):
                    total = _num(parts[1])
        else:
            # single field: maybe "date, total" CSV or just items
            csv = [p.strip() for p in line.split(",")]
            if len(csv) == 2 and _num(csv[1]) is not None and not re.search(r"[a-z]", csv[1], re.I):
                when, total = _parse_date(csv[0]), _num(csv[1])
            else:
                items_blob = line
        items = _parse_order_items(items_blob) if items_blob else []
        if not items and total is None:
            continue
        out.append({"when": when, "items": items, "total": total})
    return out


def _num(s: str):
    m = re.search(r"\d{1,7}(?:\.\d+)?", s or "")
    return int(float(m.group(0))) if m else None


async def _apply_imported_orders(slug: str, parsed: list[dict], order_type: str) -> dict:
    matched_cnt = unmatched = 0
    rev = 0
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, slug)
        menu = (await s.execute(select(db.MenuItem).where(
            db.MenuItem.restaurant_id == rest.id))).scalars().all()
        by_slug = {m.id: m for m in menu}
        by_name = {m.name_en.lower(): m for m in menu}
        for od in parsed:
            code = "IM" + str(random.randint(100000, 999999))
            subtotal = 0
            rows = []
            for it in od["items"]:
                nm = it["name"]
                mi = by_slug.get(_slugify(nm)) or by_name.get(nm.lower())
                if not mi:  # fuzzy: first menu item whose name contains the token
                    mi = next((m for m in menu if nm.lower() in m.name_en.lower()
                               or m.name_en.lower() in nm.lower()), None)
                price = mi.price if mi else 0
                iid = mi.id if mi else _slugify(nm)
                disp = mi.name_en if mi else nm[:120]
                if mi:
                    matched_cnt += 1
                else:
                    unmatched += 1
                subtotal += price * it["qty"]
                rows.append((iid, disp, price, it["qty"]))
            total = od["total"] if od["total"] is not None else subtotal
            if not rows and total is not None:
                subtotal = total
            when = od["when"] or datetime.now(_IST)
            order = db.Order(code=code, restaurant_id=rest.id, order_type=order_type,
                             source="imported", status="done", subtotal=subtotal, gst=0,
                             delivery=0, total=total, created_at=when)
            s.add(order)
            await s.flush()
            for iid, disp, price, qty in rows:
                s.add(db.OrderItem(order_id=order.id, item_id=iid, name=disp, unit_price=price, qty=qty))
            rev += total or 0
        await s.commit()
    return {"orders": len(parsed), "items_matched": matched_cnt, "items_unmatched": unmatched, "revenue": rev}


class OrderImportTextIn(BaseModel):
    text: str
    order_type: str = "delivery"


@app.post("/api/orders/import/text")
async def orders_import_text(body: OrderImportTextIn, owner=Depends(require_owner)):
    """Owner-only: bulk-load past/offline orders so analytics + combos have real history."""
    _need_db()
    parsed = _parse_orders_text(body.text)
    if not parsed:
        raise HTTPException(400, "No orders found. Use one order per line: "
                                 "date | Dish xQty; Dish xQty | total  (e.g. 2026-11-28 | Paneer Tikka x2; Naan x3 | 520). "
                                 "Revenue-only rows 'date, total' also work.")
    res = await _apply_imported_orders(owner["slug"], parsed, body.order_type or "delivery")
    return res


class ManualLine(BaseModel):
    id: str
    qty: int = 1


class ManualOrderIn(BaseModel):
    lines: list[ManualLine]
    customer_name: str = ""
    customer_phone: str = ""
    order_type: str = "takeaway"   # phone/walk-in default
    source: str = "phone"          # phone | dine-in
    status: str = "new"            # new so the kitchen board shows it


@app.post("/api/orders/manual")
async def orders_manual(body: ManualOrderIn, owner=Depends(require_owner)):
    """Owner-only: quick-create a phone/walk-in order from the dashboard."""
    _need_db()
    if not body.lines:
        raise HTTPException(400, "add at least one item")
    items, cfg = await menu_for(owner["slug"])
    by_id = {m["id"]: m for m in items}
    cart = [{"kind": "item", "id": l.id, "qty": max(1, l.qty)} for l in body.lines if l.id in by_id]
    if not cart:
        raise HTTPException(400, "none of the items were found on the menu")
    bill = agent_mod.price_cart(cart, items, cfg["gst_rate"], cfg["delivery_fee"], cfg["free_delivery_above"])
    code = "MN" + str(random.randint(100000, 999999))
    status = body.status if body.status in ("new", "preparing", "ready", "done") else "new"
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        if not (await _entitlement_for(s, rest))["ordering"]:
            raise HTTPException(402, "Your free trial has ended — pick a plan to resume taking orders.")
        order = db.Order(code=code, restaurant_id=rest.id, customer_name=body.customer_name,
                         customer_phone=body.customer_phone, order_type=body.order_type,
                         source=body.source if body.source in ("phone", "dine-in") else "phone",
                         status=status, subtotal=bill["subtotal"], gst=bill["gst"],
                         delivery=bill["delivery"], total=bill["total"])
        s.add(order)
        await s.flush()
        for c in cart:
            m = by_id[c["id"]]
            s.add(db.OrderItem(order_id=order.id, item_id=c["id"], name=m["name_en"],
                               unit_price=m["price"], qty=c["qty"]))
        await s.commit()
        _rid = rest.id
    # push to any other open dashboards (kitchen tablet); no WhatsApp — the owner just entered this
    _publish(_rid, {"code": code, "total": bill["total"], "type": body.order_type,
                    "source": "phone", "customer": body.customer_name,
                    "items": _cart_items_summary(cart, by_id)})
    return {"code": code, **bill, "status": status}


@app.get("/api/orders/stream")
async def orders_stream(token: str = Query(...)):
    """Server-Sent Events: pushes each new order to the owner dashboard instantly.
    EventSource can't send headers, so the owner token comes as ?token=."""
    _need_db()
    owner = _decode_owner_token(token)
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        rid = rest.id

    async def gen():
        q = _subscribe(rid)
        try:
            yield "retry: 3000\n\n"            # tell the browser to reconnect after 3s if dropped
            yield ": connected\n\n"
            while True:
                try:
                    payload = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"event: order\ndata: {json.dumps(payload)}\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"          # heartbeat so proxies keep the connection open
        finally:
            _unsubscribe(rid, q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                                      "Connection": "keep-alive"})


# ---------- WhatsApp alert settings (CallMeBot) ----------
class WAIn(BaseModel):
    phone: str = ""
    apikey: str = ""


@app.get("/api/notify/whatsapp")
async def get_wa(owner=Depends(require_owner)):
    _need_db()
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        return {"phone": rest.wa_phone or "", "configured": bool(rest.wa_phone and rest.wa_apikey)}


@app.post("/api/notify/whatsapp")
async def set_wa(body: WAIn, owner=Depends(require_owner)):
    _need_db()
    phone = re.sub(r"[^\d+]", "", body.phone or "")
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        rest.wa_phone = phone[:24]
        if (body.apikey or "").strip():        # keep existing key if the field is left blank
            rest.wa_apikey = body.apikey.strip()[:64]
        await s.commit()
        configured = bool(rest.wa_phone and rest.wa_apikey)
    return {"ok": True, "phone": phone, "configured": configured}


@app.post("/api/notify/whatsapp/test")
async def test_wa(owner=Depends(require_owner)):
    _need_db()
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        phone, apikey, name = rest.wa_phone, rest.wa_apikey, rest.name
    if not (phone and apikey):
        raise HTTPException(400, "Add your WhatsApp number and CallMeBot API key first.")
    await _send_whatsapp(phone, apikey,
                         f"✅ {name}: Dinely order alerts are on. You'll get a message here for every new order.")
    return {"ok": True}


# ---------- super-admin (platform owner) ----------
class AdminCredIn(BaseModel):
    username: str
    password: str


@app.get("/api/admin/exists")
async def admin_exists():
    if db.SessionLocal is None:
        return {"exists": False}
    async with db.SessionLocal() as s:
        n = (await s.execute(select(db.AdminUser))).scalars().first()
        return {"exists": n is not None}


@app.post("/api/admin/setup")
async def admin_setup(body: AdminCredIn):
    """First-run: create the single platform admin. Locked once one exists."""
    _need_db()
    user = body.username.strip()
    if len(user) < 3 or len(body.password) < 6:
        raise HTTPException(400, "username min 3 chars, password min 6 chars")
    async with db.SessionLocal() as s:
        if (await s.execute(select(db.AdminUser))).scalars().first():
            raise HTTPException(409, "admin already configured")
        s.add(db.AdminUser(username=user, pw_hash=_hash_pw(body.password)))
        await s.commit()
    return {"token": _admin_token(user), "username": user}


@app.post("/api/admin/login")
async def admin_login(body: AdminCredIn):
    _need_db()
    user = body.username.strip()
    async with db.SessionLocal() as s:
        admin = (await s.execute(select(db.AdminUser).where(db.AdminUser.username == user))).scalar_one_or_none()
        if not admin or not _verify_pw(body.password, admin.pw_hash):
            raise HTTPException(401, "invalid username or password")
    return {"token": _admin_token(user), "username": user}


@app.get("/api/admin/stats")
async def admin_stats(_admin: str = Depends(require_admin)):
    if db.SessionLocal is None:
        return {"configured": False, "restaurants": 0, "orders": 0, "revenue": 0}
    async with db.SessionLocal() as s:
        rests = (await s.execute(select(db.Restaurant))).scalars().all()
        orders = (await s.execute(select(db.Order))).scalars().all()
        return {"configured": True, "restaurants": len(rests), "orders": len(orders),
                "revenue": sum(o.total for o in orders)}


@app.get("/api/admin/restaurants")
async def admin_restaurants(_admin: str = Depends(require_admin)):
    if db.SessionLocal is None:
        return {"restaurants": []}
    async with db.SessionLocal() as s:
        rests = (await s.execute(select(db.Restaurant))).scalars().all()
        out = []
        for r in rests:
            orders = (await s.execute(select(db.Order).where(db.Order.restaurant_id == r.id))).scalars().all()
            out.append({"slug": r.slug, "name": r.name, "city": r.city, "orders": len(orders),
                        "revenue": sum(o.total for o in orders), "created_at": r.created_at.isoformat()})
        return {"restaurants": out}


@app.post("/api/admin/restaurants")
async def admin_create_restaurant(body: RestaurantIn, _admin: str = Depends(require_admin)):
    _need_db()
    import re as _re
    slug = body.slug or _re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-")
    if not slug:
        raise HTTPException(400, "invalid name")
    async with db.SessionLocal() as s:
        existing = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
        if existing:
            raise HTTPException(409, "a restaurant with this name already exists")
        rest = db.Restaurant(slug=slug, name=body.name, city=body.city, gst_rate=0.05,
                             delivery_fee=30, free_delivery_above=299)
        s.add(rest)
        await s.flush()
        if body.seed_menu:
            for m in SEED["items"]:
                s.add(db.MenuItem(restaurant_id=rest.id, id=m["id"], name_en=m["name_en"], name_hi=m["name_hi"],
                                  name_gu=m["name_gu"], price=m["price"], veg=m["veg"], jain=m.get("jain", False),
                                  category=m["category"], emoji=m["emoji"], sold30d=m["sold30d"]))
        await s.commit()
    return {"slug": slug, "name": body.name, "city": body.city, "orders": 0, "revenue": 0}


# ---------- owner auth (restaurant self-serve login) ----------
def _make_token(email: str, slug: str) -> str:
    msg = f"{email}|{slug}"
    sig = hmac.new(AUTH_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:24]
    return base64.urlsafe_b64encode(f"{msg}|{sig}".encode()).decode()


class SignupIn(BaseModel):
    restaurant_name: str
    city: str = ""
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


@app.post("/api/auth/signup")
async def signup(body: SignupIn):
    _need_db()
    if len(body.password) < 6:
        raise HTTPException(400, "password must be at least 6 characters")
    slug = re.sub(r"[^a-z0-9]+", "-", body.restaurant_name.lower()).strip("-")
    if not slug:
        raise HTTPException(400, "invalid restaurant name")
    email = body.email.strip().lower()
    async with db.SessionLocal() as s:
        if (await s.execute(select(db.Owner).where(db.Owner.email == email))).scalar_one_or_none():
            raise HTTPException(409, "an account with this email already exists")
        if (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none():
            raise HTTPException(409, "a restaurant with this name already exists")
        rest = db.Restaurant(slug=slug, name=body.restaurant_name, city=body.city, gst_rate=0.05,
                             delivery_fee=30, free_delivery_above=299)
        s.add(rest)
        await s.flush()
        # New restaurants start empty — they import their real menu in onboarding (no demo data).
        s.add(db.Owner(email=email, pw_hash=_hash_pw(body.password), restaurant_id=rest.id))
        await s.commit()
    return {"token": _make_token(email, slug), "restaurant": slug, "name": body.restaurant_name, "email": email}


@app.post("/api/auth/login")
async def login(body: LoginIn):
    _need_db()
    email = body.email.strip().lower()
    async with db.SessionLocal() as s:
        owner = (await s.execute(select(db.Owner).where(db.Owner.email == email))).scalar_one_or_none()
        if not owner or not _verify_pw(body.password, owner.pw_hash):
            raise HTTPException(401, "invalid email or password")
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.id == owner.restaurant_id))).scalar_one()
    return {"token": _make_token(email, rest.slug), "restaurant": rest.slug, "name": rest.name, "email": email}


# ---------- billing (Phase 5b: self-serve plans via Razorpay) ----------
# Prices in ₹/month. Edit freely — the frontend reads these live from /api/billing/plans.
# Two tracks, keyed to whether the restaurant already has a website:
#   site   = they have their own website -> we only power the agent widget (cheaper)
#   hosted = no website -> we host their whole ordering page + QR (costs a bit more)
# Plan ids are "<track>_<tier>" (e.g. "site_pro", "hosted_starter").
PLANS = {
    "site": {
        "starter": {"name": "Starter", "price": 799,
                    "tagline": "Add the AI agent to your site",
                    "features": ["AI chat agent (Guj/Hindi/English)", "Embed widget on your website",
                                 "Owner dashboard + live orders", "1 outlet"]},
        "pro": {"name": "Pro", "price": 1999, "popular": True,
                "tagline": "The full AI ordering stack",
                "features": ["Everything in Starter", "Voice agent (browser)", "Smart profit combos",
                             "Menu import (CSV / paste / photo)", "Sales analytics"]},
        "business": {"name": "Business", "price": 3999,
                     "tagline": "Scale across outlets",
                     "features": ["Everything in Pro", "Live phone calls (Exotel)", "Up to 5 outlets",
                                  "Priority support"]},
    },
    "hosted": {
        "starter": {"name": "Starter", "price": 999,
                    "tagline": "Get online and take orders",
                    "features": ["AI chat agent (Guj/Hindi/English)", "Hosted ordering page + table QR",
                                 "Owner dashboard + live orders", "1 outlet"]},
        "pro": {"name": "Pro", "price": 2499, "popular": True,
                "tagline": "The full AI ordering stack",
                "features": ["Everything in Starter", "Voice agent (browser)", "Smart profit combos",
                             "Menu import (CSV / paste / photo)", "Sales analytics"]},
        "business": {"name": "Business", "price": 4999,
                     "tagline": "Scale across outlets",
                     "features": ["Everything in Pro", "Live phone calls (Exotel)", "Up to 5 outlets",
                                  "Priority support", "Custom domain"]},
    },
}


def _resolve_track(track: str | None) -> str:
    return "site" if track in ("site", "yes") else "hosted"


def _get_plan(plan_id: str):
    """plan_id is '<track>_<tier>' (e.g. 'site_pro'). Returns (plan_dict, track, tier) or (None,.. )."""
    if not plan_id or "_" not in plan_id:
        return None, None, None
    track, tier = plan_id.split("_", 1)
    return (PLANS.get(track, {}).get(tier), track, tier)
RZP_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RZP_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")


async def _rest_by_slug(s, slug: str):
    rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == slug))).scalar_one_or_none()
    if not rest:
        raise HTTPException(404, "restaurant not found")
    return rest


# ---- trial + entitlement (the revenue gate) ----
TRIAL_DAYS = 14
DEMO_SLUGS = {"spice-garden"}  # public showcase tenants — never gated


def _aware(dt):
    return dt if (dt is None or dt.tzinfo) else dt.replace(tzinfo=timezone.utc)


def _entitlement(rest, sub):
    """Returns ordering entitlement: trialing (within 14 days), active (paid), or expired."""
    if rest.slug in DEMO_SLUGS:
        return {"state": "active", "plan": "demo", "ordering": True,
                "trial_end": None, "period_end": None, "days_left": None}
    now = datetime.now(timezone.utc)
    trial_end = _aware(rest.created_at or now) + timedelta(days=TRIAL_DAYS)
    pe = _aware(sub.period_end) if sub else None
    if sub and sub.status == "active" and pe and pe > now:
        return {"state": "active", "plan": sub.plan, "ordering": True,
                "trial_end": trial_end.isoformat(), "period_end": pe.isoformat(), "days_left": None}
    if now < trial_end:
        return {"state": "trialing", "plan": "trial", "ordering": True,
                "trial_end": trial_end.isoformat(), "period_end": None,
                "days_left": max(0, (trial_end - now).days)}
    return {"state": "expired", "plan": (sub.plan if sub else "trial"), "ordering": False,
            "trial_end": trial_end.isoformat(), "period_end": None, "days_left": 0}


async def _entitlement_for(s, rest):
    sub = (await s.execute(select(db.Subscription).where(
        db.Subscription.restaurant_id == rest.id))).scalar_one_or_none()
    return _entitlement(rest, sub)


ORDERING_PAUSED_MSG = ("Ordering is paused — this restaurant's free trial has ended. "
                       "The owner needs to pick a plan to start taking orders again.")


@app.get("/api/billing/plans")
async def billing_plans(track: str | None = None):
    t = _resolve_track(track)
    return {"track": t,
            "plans": [{"id": f"{t}_{tier}", "tier": tier, **v} for tier, v in PLANS[t].items()],
            "live": bool(RZP_KEY_ID and RZP_KEY_SECRET), "key_id": RZP_KEY_ID}


@app.get("/api/billing/status")
async def billing_status(owner=Depends(require_owner)):
    _need_db()
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        sub = (await s.execute(select(db.Subscription).where(db.Subscription.restaurant_id == rest.id))).scalar_one_or_none()
        ent = _entitlement(rest, sub)
        # status mirrors entitlement state so the UI can show trial/active/expired clearly
        return {"plan": ent["plan"], "status": ent["state"], "ordering": ent["ordering"],
                "days_left": ent["days_left"], "trial_end": ent["trial_end"],
                "period_end": ent["period_end"]}


class BillingOrderIn(BaseModel):
    plan: str


@app.post("/api/billing/order")
async def billing_order(body: BillingOrderIn, owner=Depends(require_owner)):
    _need_db()
    plan, track, tier = _get_plan(body.plan)
    if not plan:
        raise HTTPException(400, "unknown plan")
    amount = plan["price"] * 100  # paise
    if not (RZP_KEY_ID and RZP_KEY_SECRET):
        return {"demo": True, "plan": body.plan, "amount": plan["price"], "plan_name": plan["name"]}
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            "https://api.razorpay.com/v1/orders",
            auth=(RZP_KEY_ID, RZP_KEY_SECRET),
            json={"amount": amount, "currency": "INR", "receipt": f"{owner['slug']}-{body.plan}",
                  "notes": {"slug": owner["slug"], "plan": body.plan}},
        )
    if r.status_code >= 300:
        raise HTTPException(502, "could not create payment order")
    o = r.json()
    return {"demo": False, "order_id": o["id"], "amount": amount, "currency": "INR",
            "key_id": RZP_KEY_ID, "plan": body.plan, "plan_name": plan["name"]}


async def _activate_plan(slug: str, plan: str, order_id: str = "", payment_id: str = ""):
    end = datetime.now(timezone.utc) + timedelta(days=30)
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, slug)
        sub = (await s.execute(select(db.Subscription).where(db.Subscription.restaurant_id == rest.id))).scalar_one_or_none()
        if sub:
            sub.plan, sub.status, sub.period_end = plan, "active", end
            sub.rzp_order_id, sub.rzp_payment_id = order_id, payment_id
        else:
            s.add(db.Subscription(restaurant_id=rest.id, plan=plan, status="active",
                                  rzp_order_id=order_id, rzp_payment_id=payment_id, period_end=end))
        await s.commit()
    return end


class BillingVerifyIn(BaseModel):
    plan: str
    razorpay_order_id: str = ""
    razorpay_payment_id: str = ""
    razorpay_signature: str = ""


@app.post("/api/billing/verify")
async def billing_verify(body: BillingVerifyIn, owner=Depends(require_owner)):
    _need_db()
    if _get_plan(body.plan)[0] is None:
        raise HTTPException(400, "unknown plan")
    if not (RZP_KEY_ID and RZP_KEY_SECRET):
        # No gateway configured — activate directly (demo). Mark so UI can show a banner.
        end = await _activate_plan(owner["slug"], body.plan)
        return {"ok": True, "demo": True, "plan": body.plan, "period_end": end.isoformat()}
    expect = hmac.new(RZP_KEY_SECRET.encode(),
                      f"{body.razorpay_order_id}|{body.razorpay_payment_id}".encode(),
                      hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expect, body.razorpay_signature):
        raise HTTPException(400, "payment verification failed")
    end = await _activate_plan(owner["slug"], body.plan, body.razorpay_order_id, body.razorpay_payment_id)
    return {"ok": True, "demo": False, "plan": body.plan, "period_end": end.isoformat()}


# ---------- menu import (Phase 5c: CSV / paste / photo) ----------
_NONVEG = ("chicken", "mutton", "fish", "egg", "prawn", "keema", "lamb", "beef", "meat", "non veg", "non-veg")


def _slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "item"


def _parse_menu_text(text: str) -> list[dict]:
    """Tolerant parser for pasted menus and CSV. Each line needs a name and a trailing/second price."""
    out, seen = [], set()
    for raw in text.splitlines():
        line = raw.strip().strip("|").strip()
        if not line:
            continue
        low = line.lower()
        if low.split(",")[0] in ("name", "item", "dish") or low.startswith(("name\t", "item\t")):
            continue  # header row
        name = price = None
        cat, veg = "", None
        parts = [p.strip() for p in re.split(r"[,\t|]", line) if p.strip()]
        if len(parts) >= 2 and re.fullmatch(r"(?:₹|rs\.?|inr)?\s*\d{2,6}(?:\.\d+)?", parts[1], re.I):
            name = parts[0]
            price = int(float(re.sub(r"[^\d.]", "", parts[1])))
            if len(parts) >= 3:
                cat = parts[2]
            if len(parts) >= 4:
                v = parts[3].lower()
                veg = not ("non" in v or v in ("n", "nonveg"))
        else:
            m = re.search(r"(.+?)[\s\-:–—]+(?:₹|rs\.?|inr)?\s*(\d{2,6})(?:\.\d+)?\s*$", line, re.I)
            if m:
                name = m.group(1).strip(" -:–—").strip()
                price = int(m.group(2))
        if not name or price is None:
            continue
        iid = _slugify(name)
        if iid in seen:
            continue
        seen.add(iid)
        if veg is None:
            veg = not any(w in name.lower() for w in _NONVEG)
        out.append({"id": iid, "name_en": name[:120], "price": price, "veg": veg,
                    "category": cat[:40], "emoji": ""})
    return out


async def _apply_menu_items(slug: str, parsed: list[dict], mode: str) -> int:
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, slug)
        if mode == "replace":
            await s.execute(delete(db.MenuItem).where(db.MenuItem.restaurant_id == rest.id))
        else:
            have = set((await s.execute(select(db.MenuItem.id).where(
                db.MenuItem.restaurant_id == rest.id))).scalars().all())
            parsed = [p for p in parsed if p["id"] not in have]
        for p in parsed:
            s.add(db.MenuItem(restaurant_id=rest.id, id=p["id"], name_en=p["name_en"], name_hi="", name_gu="",
                              price=p["price"], veg=p["veg"], jain=False, category=p.get("category", ""),
                              emoji=p.get("emoji", ""), sold30d=0))
        await s.commit()
    _MENU_BY_SLUG.pop(slug, None)  # drop cache so the agent/store see the new menu
    return len(parsed)


class MenuImportTextIn(BaseModel):
    text: str
    mode: str = "append"  # append | replace


@app.post("/api/menu/import/text")
async def menu_import_text(body: MenuImportTextIn, owner=Depends(require_owner)):
    _need_db()
    parsed = _parse_menu_text(body.text)
    if not parsed:
        raise HTTPException(400, "No menu lines found. Use 'Dish name - price' per line, or CSV: name,price,category,veg.")
    n = await _apply_menu_items(owner["slug"], parsed, "replace" if body.mode == "replace" else "append")
    return {"imported": n, "mode": body.mode,
            "items": [{"name": p["name_en"], "price": p["price"], "veg": p["veg"]} for p in parsed]}


def _gemini_ocr_menu(img_bytes: bytes, mime: str, key: str) -> list[dict]:
    import google.generativeai as genai  # type: ignore
    genai.configure(api_key=key)
    model = genai.GenerativeModel("gemini-1.5-flash")
    prompt = (
        "Extract the food menu from this image as STRICT JSON: "
        '{"items":[{"name","price","veg","category"}]}. '
        "price = integer rupees, no symbol. veg = true unless clearly non-veg (chicken/mutton/fish/egg/prawn). "
        "category = the section heading if visible else \"\". Only include items that have a visible price. JSON only."
    )
    resp = model.generate_content([prompt, {"mime_type": mime, "data": img_bytes}])
    rawtxt = (resp.text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    data = json.loads(rawtxt)
    out, seen = [], set()
    for it in data.get("items", []):
        name = str(it.get("name", "")).strip()
        try:
            price = int(float(re.sub(r"[^\d.]", "", str(it.get("price")))))
        except Exception:
            continue
        if not name or price <= 0:
            continue
        iid = _slugify(name)
        if iid in seen:
            continue
        seen.add(iid)
        out.append({"id": iid, "name_en": name[:120], "price": price,
                    "veg": bool(it.get("veg", True)), "category": str(it.get("category", ""))[:40], "emoji": ""})
    return out


class MenuImportImageIn(BaseModel):
    image_base64: str
    mode: str = "append"


@app.post("/api/menu/import/image")
async def menu_import_image(body: MenuImportImageIn, owner=Depends(require_owner)):
    _need_db()
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(503, "Photo import needs GEMINI_API_KEY set on the server.")
    raw = body.image_base64.split(",", 1)[-1]
    try:
        img = base64.b64decode(raw)
    except Exception:
        raise HTTPException(400, "invalid image data")
    mime = "image/png" if img[:4] == b"\x89PNG" else "image/jpeg"
    try:
        parsed = await anyio.to_thread.run_sync(_gemini_ocr_menu, img, mime, key)
    except Exception:
        raise HTTPException(502, "could not read the menu photo — try a clearer image or paste the text")
    if not parsed:
        raise HTTPException(400, "no priced items found in the photo")
    n = await _apply_menu_items(owner["slug"], parsed, "replace" if body.mode == "replace" else "append")
    return {"imported": n, "mode": body.mode,
            "items": [{"name": p["name_en"], "price": p["price"], "veg": p["veg"]} for p in parsed]}


class MenuCostsIn(BaseModel):
    costs: dict[str, int]   # menu item id -> cost (₹). Used for true margin in the combo engine.


@app.post("/api/menu/costs")
async def menu_costs(body: MenuCostsIn, owner=Depends(require_owner)):
    """Owner sets real per-item cost so the combo engine optimizes true profit margin."""
    _need_db()
    async with db.SessionLocal() as s:
        rest = await _rest_by_slug(s, owner["slug"])
        rows = (await s.execute(select(db.MenuItem).where(db.MenuItem.restaurant_id == rest.id))).scalars().all()
        n = 0
        for m in rows:
            if m.id in body.costs:
                try:
                    m.cost = max(0, min(int(body.costs[m.id]), m.price))
                    n += 1
                except Exception:
                    continue
        await s.commit()
    _MENU_BY_SLUG.pop(owner["slug"], None)  # refresh margins used by the agent
    return {"updated": n}


# ---------- voice: high-accuracy Indian-language speech-to-text (Sarvam) ----------
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
_LANG_MAP = {"en": "en-IN", "hi": "hi-IN", "gu": "gu-IN", "en-IN": "en-IN", "hi-IN": "hi-IN", "gu-IN": "gu-IN"}


class VoiceIn(BaseModel):
    audio_base64: str
    language: str | None = None   # "gu"/"hi"/"en" (or *-IN); omit for auto-detect
    restaurant: str = "spice-garden"


@app.get("/api/voice/config")
async def voice_config():
    """Widget asks this on load: use Sarvam (high accuracy) if a key is set, else the browser engine."""
    return {"engine": "sarvam" if SARVAM_API_KEY else "browser"}


@app.post("/api/voice/transcribe")
async def voice_transcribe(body: VoiceIn):
    """Transcribe recorded mic audio with Sarvam's Indian-language ASR (Saaras).
    Returns the text so the widget can feed it into the normal agent chat turn."""
    if not SARVAM_API_KEY:
        raise HTTPException(503, "high-accuracy voice not configured")
    raw = body.audio_base64.split(",", 1)[-1]
    try:
        audio = base64.b64decode(raw)
    except Exception:
        raise HTTPException(400, "invalid audio")
    if len(audio) < 800:
        raise HTTPException(400, "no speech detected — hold the mic and speak")
    data = {"model": "saaras:v4", "mode": "transcribe"}
    lang = _LANG_MAP.get((body.language or "").strip())
    if lang:
        data["language_code"] = lang
    # bias ASR toward THIS restaurant's dish names so mis-heard items are rarer
    # (Sarvam keyterms: saaras:v4 only, max 50 terms, <=64 chars each)
    try:
        items, _cfg = await menu_for(body.restaurant)
        terms: list[str] = []
        for key in ("name_en", "name_gu", "name_hi"):
            for m in sorted(items, key=lambda x: x.get("sold30d", 0), reverse=True):
                v = (m.get(key) or "").strip()
                if v and len(v) <= 64 and v not in terms:
                    terms.append(v)
                    if len(terms) >= 50:
                        break
            if len(terms) >= 50:
                break
        if terms:
            data["keyterms"] = json.dumps(terms, ensure_ascii=False)
    except Exception:
        pass  # keyterms are a nice-to-have; never block transcription
    files = {"file": ("audio.webm", audio, "audio/webm")}
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post("https://api.sarvam.ai/speech-to-text",
                                  headers={"api-subscription-key": SARVAM_API_KEY}, data=data, files=files)
    except Exception:
        raise HTTPException(502, "voice service unreachable")
    if r.status_code >= 300:
        raise HTTPException(502, "could not transcribe audio")
    j = r.json()
    return {"transcript": (j.get("transcript") or "").strip(),
            "language": j.get("language_code") or j.get("language") or lang}


@app.post("/api/voice/exotel")
async def exotel_webhook(payload: dict):
    """Placeholder for the telephony webhook (Exotel/Twilio).
    In production this receives speech-to-text from Sarvam/Deepgram, calls
    agent.respond(), and returns TTS instructions. Stubbed for Phase 3 setup."""
    return {"status": "received", "note": "wire Exotel + Sarvam here to take live phone calls"}
