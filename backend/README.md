# RestroAI Backend (FastAPI)

Order API, live-order board data, and **Riya** — the AI ordering agent — for the RestroAI platform. Multi-tenant: every row is scoped to a `restaurant_id`.

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql+asyncpg://user:pass@ep-xxx.aws.neon.tech/neondb"
# optional, for LLM-powered understanding:
export GEMINI_API_KEY="..."
uvicorn main:app --reload --port 8000
```

The menu seeds automatically on first boot. Without `DATABASE_URL`, the agent endpoint still works (it's stateless); order/menu persistence returns 503.

## Database (Neon recommended)

Neon's free Postgres auto-suspends when idle and **resumes on the next query** (data is never deleted) — unlike Supabase Free, which pauses after 7 days and needs a manual restore. Create a project at neon.tech, copy the connection string into `DATABASE_URL`, and you're set. The same code runs on Supabase or any Postgres.

## Deploy (Render)

`render.yaml` at the repo root is a one-click blueprint: render.com → New → Blueprint → pick `restro-ai`. Set `DATABASE_URL` (Neon) and optionally `GEMINI_API_KEY` in the dashboard.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | liveness + whether DB/LLM are configured |
| GET | `/api/menu?restaurant=spice-garden` | menu for a restaurant |
| POST | `/api/agent/chat` | one turn with Riya (stateless) |
| POST | `/api/orders` | create an order (website/checkout) |
| GET | `/api/orders?status=new` | live-order board (dashboard) |
| PATCH | `/api/orders/{code}/status` | kitchen moves an order |
| POST | `/api/voice/exotel` | phone webhook (stub — wire Exotel + Sarvam) |

### `POST /api/agent/chat`

Stateless turn — the client echoes the cart + context back each time:

```json
{ "message": "2 paneer butter masala and 4 naan", "lang": "en", "cart": [] }
```

Returns `{ reply, cart, bill, awaiting, pending_combo, address, order }`. When the
conversation reaches confirmation, `order` holds the placed order code and bill.

## The agent (`agent.py`)

- **With `GEMINI_API_KEY`:** Gemini extracts items & intent from code-switched Gujarati/Hindi/English speech.
- **Without it:** a dependency-free rule-based parser (aliases + number-words across scripts) handles it — same behaviour as the browser demo.

For real phone calls, point Exotel (or Twilio) at `/api/voice/exotel`, transcribe with Sarvam AI (Indian languages) or Deepgram, pass text to `agent.respond()`, and speak replies back with Sarvam/ElevenLabs TTS.
