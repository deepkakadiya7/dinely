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
| 2 | Restaurant dashboard (live orders, analytics, combo engine on real data) + Supabase | ⏳ Next |
| 3 | AI voice agent (browser call demo → real phone number via Exotel/Twilio) | Planned |
| 4 | Super admin portal: multi-restaurant onboarding, plans, usage, billing | Planned |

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
