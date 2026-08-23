# Local Development Setup

All services default to port **8000**, which collides if you run more than one
at a time. Use the ports below instead.

## Prerequisites

- Python 3.11+ (one venv per service — they are not interchangeable, versions differ)
- Node.js 18+ (Frontend)
- MongoDB running locally (`mongodb://localhost:27017`) — only needed by `Backend`

## Services

| Service | Directory | Run command | Port | `.env` required? |
|---|---|---|---|---|
| Backend | `Backend/` | `uvicorn main:app --reload --port 8000` | 8000 | Yes — copy `.env.example` → `.env` (Mongo URI, JWT secret, Razorpay keys) |
| Astrotechengine (API) | `Astrotechengine/` | `uvicorn app.main:app --reload --port 8001` | 8001 | No |
| Astrotechengine (Gradio UI) | `Astrotechengine/` | `set GRADIO_SERVER_PORT=8011 && python gradio_app.py` | 8011 | No |
| AIBotRAG chatbot | `AIBotRAG/ai_chatbot/` | `uvicorn main:app --reload --port 8002` | 8002 | Yes — copy `.env.example` → `.env` (LLM/embedding provider + API keys) |
| tajik_varshphal (smoke test only, `/health`) | `tajik_varshphal/` | `uvicorn main:app --reload --port 8003` | 8003 | No |
| HowisthedayPanchang API | `Backend/HowisthedayPanchang/` | `python main.py` | 7860 | No |
| HowisthedayPanchang Gradio UI | `Backend/HowisthedayPanchang/` | `python gradio_ui.py` | 7861 | No |
| Frontend | `Frontend/` | `npm run dev` | 5173 | Yes — copy `.env.example` → `.env` (`VITE_API_URL=http://127.0.0.1:8000`, Razorpay test key) |

Each service has its own virtualenv (`.venv/`). Set one up per service before
running it:

```
cd <service-dir>
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

`Backend/venv/` (old-style, no dot) can be deleted once you've recreated
`Backend/.venv/` the same way.

## MongoDB

Point `Backend/.env`'s `MONGO_URI` at a local `mongod` instance
(`mongodb://localhost:27017`, already the default). Install and start
MongoDB Community Server locally, or run it in a container, before starting
`Backend` — every DB-touching route (signup, login, orders, payments,
consultations) depends on it being reachable.

## Health checks

- Backend: `GET http://127.0.0.1:8000/`
- Astrotechengine: `GET http://127.0.0.1:8001/health` (if defined) or root
- AIBotRAG: `GET http://127.0.0.1:8002/` or the mounted `/ui` Gradio page
- tajik_varshphal: `GET http://127.0.0.1:8003/health`
- Panchang: `GET http://127.0.0.1:7860/`
- Frontend: open `http://127.0.0.1:5173/`

## Regression tests

```
cd Backend && python -m pytest tests/
cd Astrotechengine && python -m pytest tests/
cd Backend/HowisthedayPanchang && python -m pytest tests/
cd tajik_varshphal && python -m pytest tests/   # smoke-only, unused/orphaned service
```

No automated tests exist yet for `AIBotRAG` or `Frontend` — known gap, not
covered here.

## Known gaps / notes

- `tajik_varshphal` is a diverged, orphaned duplicate of `Backend`'s report
  engine. It isn't called by anything — only run it if you want to smoke-test
  its `/health` endpoint.
- `Astroway/` (the Flutter mobile app) is a separate third-party product
  pointed at its own backend (`astro.diploy.in`) and Firebase project. It is
  not part of this platform's local dev setup.
- The "Astrology Insights for Trading" feature (`/trading-insights` on the
  Frontend, `GET /trading-insights/daily` on Backend) requires
  `Astrotechengine` to be running on port 8001 — Backend proxies to it
  server-side via the `ASTROTECHENGINE_URL` env var. If Astrotechengine isn't
  running, that one feature returns a 503; nothing else is affected.
