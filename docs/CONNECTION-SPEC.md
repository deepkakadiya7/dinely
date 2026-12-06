# RestroAI — Connection & Onboarding Spec

The single source of truth for how restaurants connect to RestroAI.
Agreed before building, because the "connection" is the tricky part.

## 1. Core principle (keep this simple)

- **ONE dashboard per restaurant — always.** The owner manages everything (orders, menu, plan) in one place.
- **ONE ordering surface per restaurant** — EITHER their own website (embed) OR our hosted page. **Never a duplicate.**
- Everything is scoped by the restaurant's slug → full data isolation (one restaurant never sees another's data).

## 2. The three roles

| Role | Who | Where they go | Login |
|---|---|---|---|
| **Customer** | the diner | the ordering surface (website or hosted page) | none |
| **Owner** | the restaurant | `/dashboard` + `/account` | email + password |
| **Super admin** | you (platform) | `/admin` | admin login |

## 3. Connection cases — the ONLY thing that varies

| Case | Customers order on | Setup action | Who does it |
|---|---|---|---|
| **A. Has a website** | their own site | paste one `<script>` line | owner / their web person |
| **B. No website** | our hosted page (link + QR) | nothing — it's ready instantly | automatic |
| **C. Wants a website built** | becomes Case A afterwards | email deepkakadiya0000@gmail.com | owner → you |

**All three feed the SAME single dashboard, in real time.** The hosted page is NOT a second dashboard — it's just the customer-facing ordering page, used only in Case B.

## 4. Onboarding flow (one question, no confusion)

1. **Sign up** — restaurant name, email, password → tenant + starter menu created.
2. **Import real menu** — paste a list / upload CSV / photo of the menu.
3. **One question: "Do you already have a website?"**
   - **Yes** → show ONLY the embed snippet (Case A).
   - **No** → show ONLY the hosted page + QR (Case B).
4. **Pick a plan** (Starter / Pro / Business) → pay (Razorpay).
5. **Live** — orders flow to the dashboard in real time.

→ Nobody ever sees a page they don't need.

## 5. Real-time behaviour

- The dashboard's **Live Orders** board auto-refreshes every ~7 seconds (polling) — no page reload.
- A new order appears with: items, combos/discounts, source (website / AI / phone), customer, total, and status.
- Owner moves it through: new → preparing → ready → done.

## 6. Edge cases & answers

| Situation | What happens |
|---|---|
| Has a website, keeps its own ordering | Can't pull data OUT of their site. They import past orders once (CSV/paste) so analytics + combos use real history, then new orders flow via the agent + manual entry |
| Has a website but can't edit it | Use the hosted page as fallback, or you build it (Case C) |
| Only on Instagram / WhatsApp, no site | Hosted page link in bio + table QR (Case B) |
| Wants both their site AND a table QR | Embed on site AND share the hosted link — both feed the one dashboard (allowed, not required) |
| Multiple outlets | Business plan; for now each outlet = its own tenant with its own dashboard |
| Backend asleep (free tier) | First request is slow (~50s), then normal |
| Sarvam voice key not set | Voice automatically falls back to the browser engine |

## 7. Data & auth model

- **Customer:** no login; order is scoped to the restaurant slug.
- **Owner:** token (email + password) → can read/modify ONLY their own orders & menu.
- **Super admin:** admin token → all tenants.

## 8. Agent capabilities

- Chat + voice. Voice uses Sarvam high-accuracy ASR when the key is set, else the browser engine.
- Languages: Gujarati, Hindi, English (including code-mixed).
- Takes the order, suggests combos/discounts, confirms, and creates the order → dashboard.

## 8a. How the dashboard stays useful — three order sources

The dashboard is only ever as complete as the orders that flow through RestroAI
(true of every POS). We make it complete via three channels, not by reading
someone else's website:

1. **Import past / offline orders** (`POST /api/orders/import/text`, owner-scoped)
   — paste/CSV of history. Unlocks analytics + combos on day one, even before any
   live order. Format: `date | Dish xQty; Dish xQty | total` (date/total optional;
   `date, total` revenue-only rows also work). Imported orders: `source=imported`,
   `status=done`, historical `created_at`. Unmatched dish names are kept by name.
2. **AI agent** — new online orders auto-flow in live.
3. **Manual quick-entry** (`POST /api/orders/manual`, owner-scoped) — phone/walk-in
   orders tapped into the dashboard in seconds (`source=phone`/`dine-in`,
   `status=new` so the kitchen board shows them).

## 9. Status

**Already built:** signup/login, owner dashboard (gated + scoped), menu import (paste/CSV/photo), billing (Razorpay), embed widget, hosted ordering page, admin portal, Sarvam voice.

**To build (this simplification):**
1. **Account page** → add the single "Do you have a website?" question; show only the matching surface (embed OR hosted page + QR).
2. **Dashboard** → real-time auto-refresh of Live Orders.
