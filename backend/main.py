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
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select, update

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
                  "emoji": m.emoji, "sold30d": m.sold30d} for m in rows]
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
    seed_menu: bool = True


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
                  "emoji": m.emoji, "sold30d": m.sold30d, "available": m.available} for m in rows]
        return {"restaurant": {"slug": rest.slug, "name": rest.name, "city": rest.city,
                               "gst_rate": rest.gst_rate, "delivery_fee": rest.delivery_fee,
                               "free_delivery_above": rest.free_delivery_above}, "items": items}


@app.post("/api/agent/chat")
async def agent_chat(body: ChatIn):
    """One conversational turn, scoped to body.restaurant. Stateless: client echoes cart + context each turn."""
    items, cfg = await menu_for(body.restaurant)
    cart = [l.model_dump(exclude_none=True) for l in body.cart]
    ctx = {"awaiting": body.awaiting, "pending_combo": body.pending_combo, "address": body.address}
    out = agent_mod.respond(body.message, body.lang, items, cart, ctx)
    bill = agent_mod.price_cart(out["cart"], items, cfg["gst_rate"], cfg["delivery_fee"], cfg["free_delivery_above"])
    placed = None
    reply = out["reply"]
    if out.get("done"):
        placed = await _place_order_from_cart(out["cart"], body.restaurant, body.lang, items, cfg, body.address or "")
        lang = body.lang if body.lang in agent_mod.CONFIRMED else "en"
        reply = agent_mod.CONFIRMED[lang].format(total=placed["total"], code=placed["code"])
    return {
        "reply": reply,
        "cart": out["cart"],
        "bill": bill,
        "awaiting": out.get("awaiting"),
        "pending_combo": out.get("pending_combo"),
        "address": out.get("address", body.address),
        "order": placed,
    }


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
    return {"code": code, **bill}


@app.get("/api/orders")
async def list_orders(restaurant: str = "spice-garden", status: str | None = None, limit: int = Query(50, le=200)):
    _need_db()
    async with db.SessionLocal() as s:
        rest = (await s.execute(select(db.Restaurant).where(db.Restaurant.slug == restaurant))).scalar_one_or_none()
        if not rest:
            raise HTTPException(404, "restaurant not found")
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
async def set_status(code: str, body: StatusIn):
    _need_db()
    if body.status not in ("new", "preparing", "ready", "done", "rejected"):
        raise HTTPException(400, "invalid status")
    async with db.SessionLocal() as s:
        res = await s.execute(update(db.Order).where(db.Order.code == code).values(status=body.status))
        await s.commit()
        if res.rowcount == 0:
            raise HTTPException(404, "order not found")
    return {"code": code, "status": body.status}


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
        for m in SEED["items"]:  # start every new restaurant with a starter menu they can edit
            s.add(db.MenuItem(restaurant_id=rest.id, id=m["id"], name_en=m["name_en"], name_hi=m["name_hi"],
                              name_gu=m["name_gu"], price=m["price"], veg=m["veg"], jain=m.get("jain", False),
                              category=m["category"], emoji=m["emoji"], sold30d=0))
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


@app.post("/api/voice/exotel")
async def exotel_webhook(payload: dict):
    """Placeholder for the telephony webhook (Exotel/Twilio).
    In production this receives speech-to-text from Sarvam/Deepgram, calls
    agent.respond(), and returns TTS instructions. Stubbed for Phase 3 setup."""
    return {"status": "received", "note": "wire Exotel + Sarvam here to take live phone calls"}
