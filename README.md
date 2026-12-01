# RestroAI

AI-powered restaurant SaaS: a multilingual AI calling agent (Gujarati / Hindi / English) that takes food orders, a smart combo engine that pairs high-selling and low-selling items, and dashboards for restaurant owners and the platform admin.

## Structure

```
restro-ai/
├── web/        Next.js 15 app (customer site now; restaurant dashboard + admin portal next)
└── backend/    FastAPI service (Phase 2+: orders API, AI agent, analytics)
```

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 1 | Demo restaurant website: multilingual menu, smart combos, cart, checkout, order tracking, table booking | ✅ Done |
| 2 | Restaurant owner dashboard: live orders/KOT, AI call center, combo engine, sales analytics, forecast, CRM, offers, reviews, settings | ✅ Done |
| 3 | AI ordering agent (Riya): browser **voice + chat** demo, multilingual order understanding, combo upselling; FastAPI + Neon backend | ✅ Done (real phone calls via Exotel = next) |
| 4 | Super-admin portal: multi-restaurant onboarding (creates real tenants), plans & billing, usage, agent config, platform analytics | ✅ Done (admin login added) |
| 5a | Self-serve SaaS: embeddable widget, hosted ordering page, owner sign-up/login | ✅ Done |
| 5b | Self-serve billing: plans + Razorpay checkout, per-tenant subscription | ✅ Done |
| 5c | Menu import: paste list / CSV / photo-OCR (Gemini vision) | ✅ Done |
| 6 | Real phone calls via Exotel, custom domains, recurring auto-billing | ⬜ Next |

### Self-serve billing (Phase 5b) & menu import (Phase 5c)

- **`web/public/account/`** — the owner's self-serve hub (served at `/account/`, behind owner login). Pick a plan (Starter ₹999 / Pro ₹2,499 / Business ₹4,999), pay via **Razorpay Checkout**, and import your real menu.
- **Billing**: `/api/billing/plans` (public), `/api/billing/order` + `/api/billing/verify` (owner-scoped). Razorpay order created server-side; payment signature verified with `RAZORPAY_KEY_SECRET`; a 30-day subscription row is written per tenant. **Works in demo mode** (instant activation, no charge) until `RAZORPAY_KEY_ID`/`RAZORPAY_KEY_SECRET` are set in the backend env — use Razorpay **test keys** (no KYC) to try the real flow.
- **Menu import**: `/api/menu/import/text` (paste list or CSV; tolerant parser, auto veg/non-veg detection) and `/api/menu/import/image` (snap a photo → **Gemini 1.5 Flash vision** → structured items; needs `GEMINI_API_KEY`). Append or replace; imported items go live instantly on the agent + ordering page (menu cache invalidated).

### Self-serve SaaS: embeddable widget + per-tenant pages + owner login (Phase 5a)

Turns RestroAI into a product restaurants sign up for themselves:
- **`web/public/widget.js`** — a one-line embeddable chat+voice agent (Shadow-DOM isolated) any restaurant pastes into their own site: `<script src="…/widget.js" data-r="their-slug"></script>`. Scoped to that restaurant's menu via `/api/agent/chat?restaurant=slug`.
- **`web/public/embed-demo/`** — a sample restaurant site ("Volcano Pizzeria") showing the widget installed.
- **`web/public/store/?r=slug`** — a hosted ordering page (menu from the backend + the widget) for restaurants without a website.
- **`web/public/login/`** — owner sign-up/login (`/api/auth/signup`, `/api/auth/login`, pbkdf2-hashed passwords). Signup creates a real tenant with a starter menu and hands back the embed snippet + hosted-page link.
- Backend is now fully per-tenant: the agent, ordering and menu all resolve by restaurant slug.

### Super-admin portal (Phase 4)

The platform owner's control panel lives at `web/public/admin/` and is served at **`/admin/`**. It shows platform MRR/ARR, all restaurants, plans (Basic/Pro/Enterprise) and billing, per-restaurant AI usage and cost, agent config, and growth analytics. **Onboarding a restaurant creates a real multi-tenant row** via `POST /api/admin/restaurants` (with a seeded menu), so each new restaurant immediately has its own website, dashboard and AI agent. Admin endpoints (`/api/admin/stats`, `/api/admin/restaurants`) are protected by admin auth: a single super-admin is created once via the portal's first-run setup (`/api/admin/setup`), stored pbkdf2-hashed in the DB (no secret in the repo), and every admin call requires an hmac-signed token from `/api/admin/login`.

### AI agent + backend (Phase 3)

- **`web/public/agent/`** — Riya, the browser ordering agent (served at **`/agent/`**). Chat + real **voice** (browser speech engine) in Gujarati / Hindi / English, builds the order live, upsells combos, confirms. Works offline with an on-device parser; production uses an LLM + Sarvam speech.
- **`backend/`** — FastAPI service (deploy on Render via `render.yaml`):
  - `POST /api/agent/chat` — Riya's brain: Gemini function-calling when `GEMINI_API_KEY` is set, else a dependency-free rule-based parser (same logic as the browser demo).
  - Orders API + live-order board (`/api/orders`), menu, status updates — multi-tenant Postgres.
  - **Neon** for the database (auto-resumes, doesn't pause like Supabase Free). Same code runs on Supabase.
  - Phone webhook `/api/voice/exotel` is stubbed — wire Exotel + Sarvam to take real calls.

Connect it: deploy the backend on Render with a Neon `DATABASE_URL`, set `NEXT_PUBLIC_API_URL` on Vercel, and the site/dashboard read live data.

### Dashboard (Phase 2)

The owner dashboard lives at `web/public/dashboard/` and is served at **`/dashboard/`** on the deployed site (e.g. `restro-ai.vercel.app/dashboard/`). It is a self-contained page that currently runs on realistic computed demo data (30 days of generated orders, calls, customers and reviews). In Phase 3 the same screens read live data from Supabase.

Modules: Overview · Live Orders (KOT board) · AI Call Center (logs + transcripts) · AI Combo Engine · Sales Analytics (trend, top/slow items, demand forecast, day×hour heatmap) · Menu Manager · Customers (CRM) · Offers · Reviews (sentiment) · Agent & Settings.

## Run locally

```bash
cd web
npm install
npm run dev     # http://localhost:3000
```

## Deploy (Vercel)

1. vercel.com → **Add New Project** → import `restro-ai` from GitHub
2. Set **Root Directory** to `web`
3. Deploy. Every push to `main` redeploys automatically.

## Demo-mode notes (Phase 1)

- Menu and sales numbers are static (`web/lib/menu.ts`); orders, cart and reservations are stored in the browser's localStorage.
- The smart combo engine is in `web/lib/combos.ts`: each bestseller is paired with a slow-selling complementary drink or dessert at 15% off.
- Order status progresses on a timer; Phase 2 drives it from the kitchen dashboard.
- No real payments are processed.
