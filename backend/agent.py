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

import difflib
import json
import os
import random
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


# ---- Real-time upsell engine (margin-driven) ----
# Quick-start gross-margin % by category. Swap for real per-item cost later.
MARGIN_RATE = {"Beverages": 0.70, "Desserts": 0.65, "Starters": 0.60,
               "Chinese": 0.58, "Punjabi": 0.55, "Gujarati": 0.55}
_DEFAULT_MARGIN = 0.55


def _margin_rate(cat: str) -> float:
    return MARGIN_RATE.get(cat, _DEFAULT_MARGIN)


def _item_cost(m: dict) -> float:
    """Real cost when the owner set one (>0), else a category-default estimate."""
    c = m.get("cost") or 0
    return float(c) if c > 0 else m["price"] * (1 - _margin_rate(m["category"]))


def _margin(m: dict) -> float:
    return max(m["price"] - _item_cost(m), 0.0)


def _ist_hour() -> int:
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).hour


def _daypart(h: int) -> str:
    if 6 <= h < 11:
        return "morning"
    if 11 <= h < 17:
        return "midday"
    if 17 <= h < 23:
        return "evening"
    return "late"


def combo_ctx(hero_category: str, now_hour: int | None = None) -> str:
    return hero_category + "|" + _daypart(_ist_hour() if now_hour is None else now_hour)


def build_combos(menu: list[dict], now_hour: int | None = None, stats: dict | None = None) -> dict:
    """Real-time upsell engine. For each bestselling main, offer the add-on that
    scores highest on: profit margin + slow-stock pressure + time-of-day fit +
    category affinity — at a margin-safe dynamic discount (never below cost).

    This replaces the old volume-only pairing: a popular-but-thin-margin item is
    no longer pushed, a high-margin one is, and the discount is deeper on slow
    stock (to move it) and lighter on fast movers.
    """
    if now_hour is None:
        now_hour = _ist_hour()
    by_id = {m["id"]: m for m in menu}
    sold = [m["sold30d"] for m in menu] or [0]
    med = _median(sold)
    max_sold = max(sold) or 1
    max_margin = max((_margin(m) for m in menu), default=1.0) or 1.0
    mains = [m for m in menu if m["category"] in ("Starters", "Gujarati", "Punjabi", "Chinese")]
    addons = [m for m in menu if m["category"] in ("Beverages", "Desserts")]
    compl = {"Starters": ["Beverages", "Desserts"], "Gujarati": ["Desserts"],
             "Punjabi": ["Beverages"], "Chinese": ["Beverages", "Desserts"]}

    def time_fit(m: dict) -> float:
        cat = m["category"]
        if 6 <= now_hour < 11:        # morning → drinks (chai/coffee)
            return 1.0 if cat == "Beverages" else 0.4
        if 17 <= now_hour < 23:       # dinner/evening → desserts + cold drinks
            return 1.0 if cat in ("Desserts", "Beverages") else 0.5
        return 0.6

    def slowness(m: dict) -> float:   # 0 (bestseller) .. 1 (slow stock to move)
        return 1.0 - min(m["sold30d"], max_sold) / max_sold

    def learned(boost: dict, hero: dict) -> float:
        # Thompson sampling: sample acceptance prob from Beta(1+accepts, 1+rejects).
        # No data -> ~uniform (explores); with data -> converges to the real rate.
        if not stats:
            return 0.5
        o, a = stats.get((combo_ctx(hero["category"], now_hour), boost["id"]), (0, 0))
        return random.betavariate(1 + a, 1 + max(o - a, 0))

    def score(boost: dict, hero: dict) -> float:
        margin_norm = _margin(boost) / max_margin
        aff = 1.0 if boost["category"] in compl.get(hero["category"], []) else 0.3
        base = 0.45 * margin_norm + 0.25 * slowness(boost) + 0.20 * time_fit(boost) + 0.10 * aff
        # learning nudges the base by ±0.15 toward what actually gets accepted here
        return base + 0.3 * (learned(boost, hero) - 0.5)

    used: set[str] = set()
    combos: dict[str, dict] = {}
    for hero in sorted([m for m in mains if m["sold30d"] > med], key=lambda m: -m["sold30d"]):
        cats = compl.get(hero["category"], [])
        cands = [b for b in addons if b["category"] in cats and b["id"] not in used and b["id"] != hero["id"]]
        if not cands:
            continue
        boost = max(cands, key=lambda b: score(b, hero))
        used.add(boost["id"])
        orig = hero["price"] + boost["price"]
        # dynamic discount: deeper on slow stock (10%..22%), capped so the combo keeps >=5% margin
        disc_rate = 0.10 + 0.12 * slowness(boost)
        cost = _item_cost(hero) + _item_cost(boost)
        max_disc = max(0.0, orig - cost * 1.05)
        disc_amt = min(orig * disc_rate, max_disc)
        price = int((orig - disc_amt) // 10) * 10 - 1          # end in 9
        price = max(price, int(cost) + 1, 1)
        combos[hero["id"]] = {"hero": hero, "boost": boost, "orig": orig,
                              "price": price, "save": orig - price, "by_id": by_id}
    return combos


def _norm(s: str) -> str:
    """lowercase, drop punctuation (keep word chars + Devanagari + Gujarati), collapse spaces."""
    return re.sub(r"\s+", " ", _TOKEN_STRIP.sub(" ", (s or "").lower())).strip()


def _menu_aliases(m: dict) -> list[str]:
    """Every way a customer might name this dish: its own en/hi/gu names, the slug,
    and any hand-tuned ALIASES. Normalized, de-duped, longest-first. Built from the
    actual menu so matching works for ANY restaurant, not just the demo items."""
    raw = [m.get("name_en"), m.get("name_hi"), m.get("name_gu"), (m.get("id") or "").replace("-", " ")]
    raw += ALIASES.get(m["id"], [])
    out, seen = [], set()
    for a in raw:
        n = _norm(a)
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    out.sort(key=len, reverse=True)
    return out


_FUZZY_THRESHOLD = 0.84   # how close a mis-heard/mis-spelled word must be to count
_MIN_FUZZY_LEN = 4        # don't fuzzy-match very short aliases (avoids false hits)


def _fold(s: str) -> str:
    """Phonetic fold for romanized Indian words so transliteration variants match:
    collapse doubled letters (tikka->tika) and merge vowels (paneer/panir -> panar).
    Indic-script text has no a/e/i/o/u so it passes through unchanged."""
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"[aeiou]+", "a", s)


def _ratio(alias: str, cand: str) -> float:
    r = difflib.SequenceMatcher(None, alias, cand).ratio()
    rf = difflib.SequenceMatcher(None, _fold(alias), _fold(cand)).ratio()
    return max(r, rf)


def _best_alias_match(alias: str, clause_norm: str, tokens: list[str]) -> tuple[float, int]:
    """Score how well `alias` appears in the clause. Returns (score 0..1, token index).
    Exact substring -> 1.0; otherwise the best fuzzy/phonetic ratio over token windows."""
    idx = clause_norm.find(alias)
    if idx >= 0:
        return 1.0, len(clause_norm[:idx].split())
    a_tok = alias.split()
    k = len(a_tok)
    if not k or not tokens:
        return 0.0, -1
    best, best_at = 0.0, -1
    for i in range(0, max(1, len(tokens) - k + 1)):
        cand = " ".join(tokens[i:i + k])
        if not cand:
            continue
        r = _ratio(alias, cand)
        if r > best:
            best, best_at = r, i
    return best, best_at


def _detect_items(text: str, menu: list[dict]) -> list[dict]:
    items: list[dict] = []
    for clause in filter(None, (c.strip() for c in _CLAUSE_SPLIT.split(text))):
        clause_norm = _norm(clause)
        if not clause_norm:
            continue
        tokens = clause_norm.split()
        numbers = [(i, _num_from(tk)) for i, tk in enumerate(tokens)]
        numbers = [(i, n) for i, n in numbers if n]

        matches = []  # (score, token_pos, item_id)
        for m in menu:
            best = (0.0, -1)
            for al in _menu_aliases(m):
                score, pos = _best_alias_match(al, clause_norm, tokens)
                if score < 1.0 and len(al) < _MIN_FUZZY_LEN:
                    continue  # too short to fuzzy-match safely
                if score > best[0]:
                    best = (score, pos)
                if best[0] >= 1.0:
                    break
            if best[0] >= _FUZZY_THRESHOLD:
                matches.append((best[0], best[1], m["id"]))

        # de-dupe items that matched the same span; keep the higher score
        matches.sort(key=lambda x: (-x[0], x[1]))
        kept, used = [], []
        for score, pos, iid in matches:
            if any(abs(pos - p) <= 1 for p in used) or iid in [k[1] for k in kept]:
                continue
            kept.append((pos, iid))
            used.append(pos)

        # quantity: nearest number token at or before the dish; else first number; else 1
        kept.sort()
        for pos, iid in kept:
            prior = [n for (i, n) in numbers if i <= pos]
            qty = prior[-1] if prior else (numbers[0][1] if numbers else 1)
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
    # yes/no by token (\b breaks on Indic combining vowel signs, so match tokens directly)
    first = re.split(r"\s+", re.sub(r"[।.!,?]+$", "", t))[0] if t else ""
    YES = {"yes", "yeah", "yep", "haan", "ha", "sure", "ok", "okay", "yup", "y",
           "हाँ", "हां", "हा", "જી", "હા", "haa", "theek", "thik", "ठीक", "બરાબર"}
    NO = {"no", "nope", "nahi", "na", "नहीं", "ना", "ના", "nako", "naa"}
    if t in YES or first in YES:
        intents.append("yes")
    if t in NO or first in NO:
        intents.append("no")
    if _has(t, ["hi", "hello", "namaste", "kem cho", "नमस्ते", "નમસ્તે", "કેમ છો"]) and len(t) < 16:
        intents.append("greet")
    return {"items": _detect_items(text, menu), "intents": intents}


# ---- optional Gemini extraction ----
# Current flash models (gemini-1.5-flash was retired Sept 2025). First that works is
# cached; the full chain is retried each call so a future retirement self-heals.
_GEMINI_MODELS = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.0-flash"]
_gemini_model_cache: dict[str, Any] = {"name": None}


def _gemini_parse(text: str, menu: list[dict], cart: list[dict] | None = None):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    try:
        import google.generativeai as genai  # type: ignore
        genai.configure(api_key=key)
        catalog = [{"id": m["id"], "name": m.get("name_en", ""),
                    "hi": m.get("name_hi", ""), "gu": m.get("name_gu", "")} for m in menu]
        incart = [{"id": c.get("id"), "qty": c.get("qty", 1)}
                  for c in (cart or []) if c.get("kind") != "combo"]
        prompt = (
            "You parse food orders for an Indian restaurant. The customer may speak Gujarati, "
            "Hindi, English or a mix, and dish names may be misspelled or mis-heard. Map what they "
            "say to dishes in MENU by meaning AND sound, using ONLY ids from MENU. Return STRICT "
            'JSON: {"items":[{"id":"<menu id>","qty":<int>}],"intents":[...]}. Give a quantity per '
            "dish (default 1). intents from: greet, price, combo, recommend, remove, jain, done, "
            "yes, no. For 'one more' / 'same again', reuse CART. If nothing matches a real dish, "
            'items=[].\nExamples: "do paneer tikka ane ek naan" -> paneer tikka x2 + naan x1. '
            '"panir tika" -> paneer tikka x1.\n'
            f"MENU={json.dumps(catalog, ensure_ascii=False)}\n"
            f"CART={json.dumps(incart)}\n"
            f"MESSAGE={json.dumps(text, ensure_ascii=False)}\nJSON:"
        )
        cached = _gemini_model_cache["name"]
        names = ([cached] if cached else []) + [n for n in _GEMINI_MODELS if n != cached]
        for nm in names:
            try:
                resp = genai.GenerativeModel(nm).generate_content(prompt)
            except Exception:
                continue  # model unavailable/retired -> try the next
            _gemini_model_cache["name"] = nm
            raw = (resp.text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            data = json.loads(raw)
            valid = {m["id"] for m in menu}
            data["items"] = [{"id": it["id"], "qty": max(1, int(it.get("qty", 1) or 1))}
                             for it in data.get("items", []) if it.get("id") in valid]
            data.setdefault("intents", [])
            return data
        return None
    except Exception:
        return None  # any failure -> fall back to rules


# ---- dialog ----
def _name(m: dict, lang: str) -> str:
    return m.get(f"name_{lang}") or m["name_en"]


def _readback(cart: list[dict], by_id: dict, lang: str) -> tuple[str, int]:
    """Itemized read-back of the cart so the customer catches any mis-heard line.
    Returns ('2× Paneer Tikka; 1× Naan', subtotal)."""
    lines, sub = [], 0
    for c in cart:
        q = c.get("qty", 1)
        if c.get("kind") == "combo":
            label = f'{_name(by_id[c["id"]], lang)} + {_name(by_id[c["boost"]], lang)}'
            price = c.get("price", 0)
        else:
            label = _name(by_id[c["id"]], lang)
            price = by_id[c["id"]]["price"]
        lines.append(f"{q}× {label}")
        sub += price * q
    return "; ".join(lines), sub


# Localized reply templates (parity with the browser agent).
REPLIES = {
    "en": {
        "ask_confirm": "Got it — please confirm your order: {items}. Subtotal ₹{sub}. Shall I place it? (yes / no)",
        "confirm_no": "No problem — tell me what to add, remove or change.",
        "combo_yes": "Added the {hero} + {boost} combo. Anything else?",
        "combo_no": "No problem. Anything else?",
        "greet": "Namaste! What would you like to order?",
        "combos": "Today's combos: {list}. Anything else?",
        "recommend": "Our bestsellers are Paneer Butter Masala, Gujarati Thali and Butter Chicken. Add one?",
        "jain_yes": "{name} — yes, a Jain option is available.",
        "jain_no": "{name} isn't marked Jain, but the kitchen can adjust.",
        "price": "{name} is ₹{price}.",
        "removed": "Removed {name}.",
        "added": "Added {items}.",
        "anything_else": " Anything else?",
        "combo_offer": " Add {boost} as a combo for ₹{price} (save ₹{save})? (yes/no)",
        "ask_address": "What's the delivery address?",
        "empty": "Your cart is empty — add something first.",
        "not_found": "Sorry, I didn't catch that item. Try: {eg}…",
    },
    "hi": {
        "ask_confirm": "ठीक है — ऑर्डर कन्फर्म करें: {items}. सबटोटल ₹{sub}. प्लेस कर दूँ? (हाँ / नहीं)",
        "confirm_no": "कोई बात नहीं — बताइए क्या जोड़ना, हटाना या बदलना है।",
        "combo_yes": "{hero} + {boost} कॉम्बो जोड़ दिया। और कुछ?",
        "combo_no": "कोई बात नहीं। और कुछ?",
        "greet": "नमस्ते! क्या ऑर्डर करेंगे?",
        "combos": "आज के कॉम्बो: {list}। और कुछ?",
        "recommend": "हमारे बेस्टसेलर हैं पनीर बटर मसाला, गुजराती थाली और बटर चिकन। कोई जोड़ूँ?",
        "jain_yes": "{name} — हाँ, जैन विकल्प उपलब्ध है।",
        "jain_no": "{name} जैन नहीं है, पर किचन एडजस्ट कर सकता है।",
        "price": "{name} ₹{price} का है।",
        "removed": "{name} हटा दिया।",
        "added": "{items} जोड़ दिया।",
        "anything_else": " और कुछ?",
        "combo_offer": " इसके साथ {boost} का कॉम्बो ₹{price} में (₹{save} की बचत)? (हाँ/नहीं)",
        "ask_address": "डिलीवरी का पता बताइए?",
        "empty": "कार्ट खाली है — पहले कुछ जोड़ें।",
        "not_found": "माफ़ कीजिए, वो आइटम समझ नहीं आया। कहिए: {eg}…",
    },
    "gu": {
        "ask_confirm": "બરાબર — ઓર્ડર કન્ફર્મ કરો: {items}. સબટોટલ ₹{sub}. પ્લેસ કરું? (હા / ના)",
        "confirm_no": "વાંધો નહીં — શું ઉમેરવું, કાઢવું કે બદલવું છે કહો.",
        "combo_yes": "{hero} + {boost} કોમ્બો ઉમેર્યું. બીજું કંઈ?",
        "combo_no": "વાંધો નહીં. બીજું કંઈ?",
        "greet": "નમસ્તે! શું ઓર્ડર કરશો?",
        "combos": "આજના કોમ્બો: {list}. બીજું કંઈ?",
        "recommend": "અમારા બેસ્ટસેલર છે પનીર બટર મસાલા, ગુજરાતી થાળી અને બટર ચિકન. કોઈ ઉમેરું?",
        "jain_yes": "{name} — હા, જૈન વિકલ્પ ઉપલબ્ધ છે.",
        "jain_no": "{name} જૈન નથી, પણ કિચન એડજસ્ટ કરી શકે.",
        "price": "{name} ₹{price} નું છે.",
        "removed": "{name} કાઢી નાખ્યું.",
        "added": "{items} ઉમેર્યું.",
        "anything_else": " બીજું કંઈ?",
        "combo_offer": " એની સાથે {boost} નો કોમ્બો ₹{price} માં (₹{save} ની બચત)? (હા/ના)",
        "ask_address": "ડિલિવરીનું સરનામું જણાવશો?",
        "empty": "કાર્ટ ખાલી છે — પહેલા કંઈક ઉમેરો.",
        "not_found": "માફ કરશો, એ વાનગી સમજાઈ નહીં. કહો: {eg}…",
    },
}

# Final confirmation message once an order is placed (code + total filled by the API).
CONFIRMED = {
    "en": "Order confirmed! \U0001f389 Total ₹{total} with GST. Arrives in ~35 min, bill sent on WhatsApp. Order #{code}.",
    "hi": "ऑर्डर कन्फर्म! \U0001f389 कुल ₹{total} GST सहित। लगभग 35 मिनट में, बिल WhatsApp पर। ऑर्डर #{code}।",
    "gu": "ઓર્ડર કન્ફર્મ! \U0001f389 કુલ ₹{total} GST સાથે. આશરે 35 મિનિટમાં, બિલ WhatsApp પર. ઓર્ડર #{code}.",
}


def respond(text: str, lang: str, menu: list[dict], cart: list[dict], ctx: dict | None = None,
            stats: dict | None = None, now_hour: int | None = None) -> dict:
    """Return {reply, cart, awaiting, pending_combo, done}. Pure + testable.
    combo_event (when present) lets the caller record bandit feedback:
    {"kind": "offer"|"accept"|"reject", "hero", "boost"}."""
    ctx = ctx or {}
    lang = lang if lang in REPLIES else "en"
    T = REPLIES[lang]
    by_id = {m["id"]: m for m in menu}
    combos = build_combos(menu, now_hour, stats)
    ai = _gemini_parse(text, menu, cart)
    rules = parse(text, menu)
    # prefer the AI's items when it found any; fuzzy rules are the (now menu-aware) safety net
    items = ai["items"] if (ai and ai.get("items")) else rules["items"]
    # union intents from both so reliable yes/no/done from rules is never lost
    intents = list(dict.fromkeys((ai.get("intents", []) if ai else []) + rules["intents"]))
    awaiting = ctx.get("awaiting")
    pending = ctx.get("pending_combo")
    pending_boost = ctx.get("pending_boost")
    pending_price = ctx.get("pending_price")

    def nm(iid):
        return _name(by_id[iid], lang)

    def out(reply, **extra):
        base = {"reply": reply, "cart": cart, "awaiting": None, "pending_combo": None, "done": False}
        base.update(extra)
        return base

    # address step -> read the order back for confirmation
    if awaiting == "address":
        rb, sub = _readback(cart, by_id, lang)
        return out(T["ask_confirm"].format(items=rb, sub=sub), awaiting="confirm", address=text)

    # pending combo yes/no — use the add-on that was actually offered (echoed by the client),
    # so learning records the real arm even though build_combos re-samples each turn.
    if pending:
        boost_id = pending_boost or (combos.get(pending) or {}).get("boost", {}).get("id")
        price = pending_price or (combos.get(pending) or {}).get("price")
        if boost_id and price and ("yes" in intents or "done" in intents):
            cart = cart + [{"kind": "combo", "id": pending, "boost": boost_id, "price": price, "qty": 1}]
            return out(T["combo_yes"].format(hero=nm(pending), boost=nm(boost_id)), cart=cart,
                       combo_event={"kind": "accept", "hero": pending, "boost": boost_id})
        if "no" in intents and boost_id:
            return out(T["combo_no"], combo_event={"kind": "reject", "hero": pending, "boost": boost_id})

    if awaiting == "confirm":
        if "no" in intents:
            return out(T["confirm_no"], address=ctx.get("address"))  # let them edit, keep address
        if "yes" in intents or "done" in intents:
            return out("confirm", done=True)

    if "greet" in intents and not items:
        return out(T["greet"])

    if "combo" in intents and not items:
        listing = "; ".join(f'{nm(c["hero"]["id"])} + {nm(c["boost"]["id"])} (₹{c["price"]})'
                            for c in list(combos.values())[:3])
        return out(T["combos"].format(list=listing))

    if "recommend" in intents and not items:
        return out(T["recommend"])

    if "jain" in intents and items:
        m = by_id[items[0]["id"]]
        key = "jain_yes" if m.get("jain") else "jain_no"
        return out(T[key].format(name=nm(m["id"])))

    if "price" in intents and items:
        m = by_id[items[0]["id"]]
        return out(T["price"].format(name=nm(m["id"]), price=m["price"]))

    if "remove" in intents and items:
        cart = [c for c in cart if c["id"] != items[0]["id"]]
        return out(T["removed"].format(name=nm(items[0]["id"])), cart=cart)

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
        reply = T["added"].format(items=", ".join(f'{it["qty"]} x {nm(it["id"])}' for it in items))
        if last_hero:
            c = combos[last_hero]
            boost_in = any(x.get("boost") == c["boost"]["id"] or x["id"] == c["boost"]["id"] for x in cart)
            if not boost_in:
                reply += T["combo_offer"].format(boost=nm(c["boost"]["id"]), price=c["price"], save=c["save"])
                return out(reply, cart=cart, pending_combo=last_hero,
                           pending_boost=c["boost"]["id"], pending_price=c["price"],
                           combo_event={"kind": "offer", "hero": last_hero, "boost": c["boost"]["id"]})
        return out(reply + T["anything_else"], cart=cart)

    if "done" in intents or "yes" in intents:
        if not cart:
            return out(T["empty"])
        if not ctx.get("address"):
            return out(T["ask_address"], awaiting="address")
        # address already known -> read the order back and wait for a yes before placing
        rb, sub = _readback(cart, by_id, lang)
        return out(T["ask_confirm"].format(items=rb, sub=sub), awaiting="confirm", address=ctx.get("address"))

    eg = ", ".join(_name(m, lang) for m in menu[:3]) if menu else ""
    return out(T["not_found"].format(eg=eg))


def price_cart(cart: list[dict], menu: list[dict], gst_rate=0.05, delivery_fee=30, free_above=299) -> dict:
    by_id = {m["id"]: m for m in menu}
    sub = 0
    for c in cart:
        price = c["price"] if c.get("kind") == "combo" else by_id[c["id"]]["price"]
        sub += price * c["qty"]
    gst = round(sub * gst_rate)
    delivery = delivery_fee if 0 < sub < free_above else 0
    return {"subtotal": sub, "gst": gst, "delivery": delivery, "total": sub + gst + delivery}
