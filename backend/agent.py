"""Riya — the ordering agent's brain.

Two paths:
  * If GEMINI_API_KEY is set, Gemini extracts items & intent from free-form,
    code-switched speech (Gujarati / Hindi / English / Hinglish).
  * Otherwise a dependency-free rule-based parser handles it. The rule engine
    mirrors the browser demo so behaviour is consistent offline.

The engine is stateless: the caller passes the current cart and gets an updated
cart back, so it works equally for the web chat widget and a phone webhook.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

# ---- number words across scripts (digits handled separately) ----
NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "a": 1, "an": 1, "couple": 2, "dozen": 12,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5, "chhe": 6,
    "be": 2, "tran": 3, "paach": 5,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6,
    "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5, "છ": 6,
}

# item slug -> match aliases (en + hi + gu + romanized)
ALIASES = {
    "paneer-tikka": ["paneer tikka", "पनीर टिक्का", "પનીર ટિક્કા"],
    "crispy-corn": ["crispy corn", "corn", "कॉर्न", "કોર્ન", "makai"],
    "chicken-tikka": ["chicken tikka", "चिकन टिक्का", "ચિકન ટિક્કા"],
    "guj-thali": ["thali", "थाली", "થાળી", "gujarati thali"],
    "khaman": ["dhokla", "khaman", "ढोकला", "खमन", "ઢોકળા", "ખમણ"],
    "undhiyu": ["undhiyu", "उंधियू", "ઊંધિયું", "undhiya"],
    "pbm": ["paneer butter", "butter masala", "pbm", "पनीर बटर", "પનીર બટર", "paneer makhani"],
    "dal-makhani": ["dal makhani", "dal makhni", "दाल मखनी", "દાલ મખની", "daal"],
    "butter-chicken": ["butter chicken", "बटर चिकन", "બટર ચિકન", "murgh makhani"],
    "naan": ["naan", "nan", "नान", "નાન"],
    "jeera-rice": ["jeera rice", "जीरा राइस", "જીરા રાઈસ", "chawal", "चावल", "ભાત"],
    "hakka": ["hakka", "noodles", "नूडल्स", "નૂડલ્સ"],
    "manchurian": ["manchurian", "मंचूरियन", "મન્ચુરિયન"],
    "chilli-chicken": ["chilli chicken", "chili chicken", "चिली चिकन", "ચિલી ચિકન"],
    "chaas": ["chaas", "chhaas", "छाछ", "છાશ", "buttermilk"],
    "lassi": ["lassi", "लस्सी", "લસ્સી"],
    "lime-soda": ["lime soda", "nimbu", "लाइम", "લાઇમ"],
    "chai": ["chai", "tea", "चाय", "ચા"],
    "gulab-jamun": ["gulab jamun", "jamun", "जामुन", "જાંબુ"],
    "shrikhand": ["shrikhand", "श्रीखंड", "શ્રીખંડ", "kesar"],
    "kulfi": ["kulfi", "कुल्फी", "કુલ્ફી"],
}

_CLAUSE_SPLIT = re.compile(r",|।|\band\b|\baur\b|\bane\b| अने | और | અને |\bplus\b|\+", re.I)
_TOKEN_STRIP = re.compile(r"[^\wऀ-ॿ઀-૿\s]", re.U)


def _num_from(tok: str):
    if tok.isdigit():
        return int(tok)
    return NUM_WORDS.get(tok)


def _median(nums: list[int]) -> float:
    s = sorted(nums)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def build_combos(menu: list[dict]) -> dict:
    """Pair each bestselling main with a slow-moving drink/dessert at 15% off."""
    by_id = {m["id"]: m for m in menu}
    med = _median([m["sold30d"] for m in menu])
    mains = [m for m in menu if m["category"] in ("Starters", "Gujarati", "Punjabi", "Chinese")]
    lows = sorted(
        [m for m in menu if m["sold30d"] < med and m["category"] in ("Beverages", "Desserts")],
        key=lambda m: m["sold30d"],
    )
    compl = {"Starters": ["Beverages", "Desserts"], "Gujarati": ["Desserts"],
             "Punjabi": ["Beverages"], "Chinese": ["Beverages", "Desserts"]}
    used: set[str] = set()
    combos: dict[str, dict] = {}
    for hero in sorted([m for m in mains if m["sold30d"] > med], key=lambda m: -m["sold30d"]):
        cats = compl.get(hero["category"], [])
        boost = next((l for l in lows if l["category"] in cats and l["id"] not in used), None)
        if not boost:
            continue
        used.add(boost["id"])
        orig = hero["price"] + boost["price"]
        price = (int((orig * 0.85 + 1) // 10) * 10) - 1
        combos[hero["id"]] = {"hero": hero, "boost": boost, "orig": orig,
                              "price": max(price, 1), "save": orig - max(price, 1), "by_id": by_id}
    return combos


def _detect_items(text: str, menu: list[dict]) -> list[dict]:
    items: list[dict] = []
    for clause in filter(None, (c.strip() for c in _CLAUSE_SPLIT.split(text))):
        low = clause.lower()
        found = []
        for m in menu:
            for al in ALIASES.get(m["id"], []):
                idx = low.find(al.lower())
                if idx >= 0:
                    found.append((idx, al, m["id"]))
                    break
        # de-dupe near-overlapping matches, keep the longer alias
        found.sort()
        kept: list[tuple] = []
        for f in found:
            clash = next((k for k in kept if abs(k[0] - f[0]) < 4), None)
            if clash:
                if len(f[1]) > len(clash[1]):
                    kept[kept.index(clash)] = f
            else:
                kept.append(f)
        # quantity: first number token in the clause
        toks = _TOKEN_STRIP.sub(" ", clause.lower()).split()
        qty = 1
        for tk in toks:
            n = _num_from(tk)
            if n:
                qty = n
                break
        for _, _, iid in kept:
            items.append({"id": iid, "qty": qty})
    return items


def _has(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def parse(text: str, menu: list[dict]) -> dict:
    t = text.lower().strip()
    intents: list[str] = []
    if _has(t, ["jain", "जैन", "જૈન"]):
        intents.append("jain")
    if _has(t, ["price", "cost", "rate", "kitna", "ketla", "bhav", "kimat", "कितना", "કેટલા", "કિંમત"]):
        intents.append("price")
    if _has(t, ["combo", "deal", "offer", "special", "कॉम्बो", "કોમ્બો"]):
        intents.append("combo")
    if _has(t, ["recommend", "suggest", "best", "popular", "famous", "सुझाव", "સૂચન"]):
        intents.append("recommend")
    if _has(t, ["remove", "cancel", "hatao", "nikal", "हटा", "કાઢ", "રદ"]):
        intents.append("remove")
    if _has(t, ["done", "finish", "bas", "enough", "final", "confirm", "complete", "बस", "કન્ફર્મ", "બસ", "कन्फर्म"]):
        intents.append("done")
    if re.match(r"^(yes|yeah|yep|haan|ha|sure|ok|okay|हाँ|हां|હા|જી)\b", t) or t == "y":
        intents.append("yes")
    if re.match(r"^(no|nope|nahi|na|नहीं|ना|ના)\b", t):
        intents.append("no")
    if _has(t, ["hi", "hello", "namaste", "kem cho", "नमस्ते", "નમસ્તે", "કેમ છો"]) and len(t) < 16:
        intents.append("greet")
    return {"items": _detect_items(text, menu), "intents": intents}


# ---- optional Gemini extraction ----
def _gemini_parse(text: str, menu: list[dict]):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        catalog = [{"id": m["id"], "name": m["name_en"]} for m in menu]
        prompt = (
            "You are an order parser for an Indian restaurant. The customer may speak "
            "Gujarati, Hindi, English or a mix. From the MESSAGE, return STRICT JSON "
            '{"items":[{"id","qty"}],"intents":[...]} using only item ids from the MENU. '
            "intents can include: greet, price, combo, recommend, remove, jain, done, yes, no.\n"
            f"MENU={json.dumps(catalog)}\nMESSAGE={json.dumps(text)}\nJSON:"
        )
        resp = model.generate_content(prompt)
        raw = (resp.text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        data = json.loads(raw)
        valid = {m["id"] for m in menu}
        data["items"] = [it for it in data.get("items", []) if it.get("id") in valid]
        data.setdefault("intents", [])
        return data
    except Exception:
        return None  # any failure -> fall back to rules


# ---- dialog ----
def _name(m: dict, lang: str) -> str:
    return m.get(f"name_{lang}") or m["name_en"]


def respond(text: str, lang: str, menu: list[dict], cart: list[dict], ctx: dict | None = None) -> dict:
    """Return {reply, cart, awaiting, pending_combo, done}. Pure + testable."""
    ctx = ctx or {}
    by_id = {m["id"]: m for m in menu}
    combos = build_combos(menu)
    parsed = _gemini_parse(text, menu) or parse(text, menu)
    intents = parsed["intents"]
    items = parsed["items"]
    awaiting = ctx.get("awaiting")
    pending = ctx.get("pending_combo")

    def nm(iid):
        return _name(by_id[iid], lang)

    # address step
    if awaiting == "address":
        return {"reply": {"en": "Got it. Shall I confirm the order?", "hi": "ठीक है। ऑर्डर कन्फर्म कर दूँ?",
                          "gu": "બરાબર. ઓર્ડર કન્ફર્મ કરું?"}[lang],
                "cart": cart, "awaiting": "confirm", "pending_combo": None, "done": False, "address": text}

    # pending combo yes/no
    if pending:
        c = combos.get(pending)
        if c and ("yes" in intents or "done" in intents):
            cart = cart + [{"kind": "combo", "id": c["hero"]["id"], "boost": c["boost"]["id"],
                            "price": c["price"], "qty": 1}]
            return {"reply": f'Added the {nm(c["hero"]["id"])} + {nm(c["boost"]["id"])} combo. Anything else?',
                    "cart": cart, "awaiting": None, "pending_combo": None, "done": False}
        if "no" in intents:
            return {"reply": "No problem. Anything else?", "cart": cart, "awaiting": None,
                    "pending_combo": None, "done": False}

    if awaiting == "confirm" and ("yes" in intents or "done" in intents):
        return {"reply": "confirm", "cart": cart, "awaiting": None, "pending_combo": None, "done": True}

    if "greet" in intents and not items:
        return {"reply": "Namaste! What would you like to order?", "cart": cart, "awaiting": None,
                "pending_combo": None, "done": False}

    if "combo" in intents and not items:
        listing = "; ".join(f'{nm(c["hero"]["id"])} + {nm(c["boost"]["id"])} (Rs {c["price"]})'
                            for c in list(combos.values())[:3])
        return {"reply": "Today's combos: " + listing, "cart": cart, "awaiting": None,
                "pending_combo": None, "done": False}

    if "recommend" in intents and not items:
        return {"reply": "Bestsellers: Paneer Butter Masala, Gujarati Thali, Butter Chicken. Add one?",
                "cart": cart, "awaiting": None, "pending_combo": None, "done": False}

    if "jain" in intents and items:
        m = by_id[items[0]["id"]]
        msg = (f'{nm(m["id"])} — yes, a Jain option is available.' if m.get("jain")
               else f'{nm(m["id"])} isn\'t marked Jain, but the kitchen can adjust.')
        return {"reply": msg, "cart": cart, "awaiting": None, "pending_combo": None, "done": False}

    if "price" in intents and items:
        m = by_id[items[0]["id"]]
        return {"reply": f'{nm(m["id"])} is Rs {m["price"]}.', "cart": cart, "awaiting": None,
                "pending_combo": None, "done": False}

    if "remove" in intents and items:
        cart = [c for c in cart if c["id"] != items[0]["id"]]
        return {"reply": f'Removed {nm(items[0]["id"])}.', "cart": cart, "awaiting": None,
                "pending_combo": None, "done": False}

    if items:
        last_hero = None
        for it in items:
            existing = next((c for c in cart if c.get("kind") != "combo" and c["id"] == it["id"]), None)
            if existing:
                existing["qty"] += it["qty"]
            else:
                cart = cart + [{"kind": "item", "id": it["id"], "qty": it["qty"]}]
            if it["id"] in combos:
                last_hero = it["id"]
        reply = "Added " + ", ".join(f'{it["qty"]} x {nm(it["id"])}' for it in items) + "."
        if last_hero:
            c = combos[last_hero]
            boost_in = any(x.get("boost") == c["boost"]["id"] or x["id"] == c["boost"]["id"] for x in cart)
            if not boost_in:
                reply += (f' Add {nm(c["boost"]["id"])} as a combo for Rs {c["price"]} '
                          f'(save Rs {c["save"]})? (yes/no)')
                return {"reply": reply, "cart": cart, "awaiting": None,
                        "pending_combo": last_hero, "done": False}
        return {"reply": reply + " Anything else?", "cart": cart, "awaiting": None,
                "pending_combo": None, "done": False}

    if "done" in intents or "yes" in intents:
        if not cart:
            return {"reply": "Your cart is empty — add something first.", "cart": cart,
                    "awaiting": None, "pending_combo": None, "done": False}
        if not ctx.get("address"):
            return {"reply": "What's the delivery address?", "cart": cart, "awaiting": "address",
                    "pending_combo": None, "done": False}
        return {"reply": "confirm", "cart": cart, "awaiting": None, "pending_combo": None, "done": True}

    return {"reply": "Sorry, I didn't catch that item. Try: thali, paneer butter masala, naan, dhokla…",
            "cart": cart, "awaiting": None, "pending_combo": None, "done": False}


def price_cart(cart: list[dict], menu: list[dict], gst_rate=0.05, delivery_fee=30, free_above=299) -> dict:
    by_id = {m["id"]: m for m in menu}
    sub = 0
    for c in cart:
        price = c["price"] if c.get("kind") == "combo" else by_id[c["id"]]["price"]
        sub += price * c["qty"]
    gst = round(sub * gst_rate)
    delivery = delivery_fee if 0 < sub < free_above else 0
    return {"subtotal": sub, "gst": gst, "delivery": delivery, "total": sub + gst + delivery}
