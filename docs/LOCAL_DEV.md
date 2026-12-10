# Local Development Setup

All services default to port **8000**, which collides if you run more than one
at a time. Use the ports below instead.

## Prerequisites

- Python 3.11+ (one venv per service — they are not interchangeable, versions differ)
- Node.js 18+ (Frontend)
- MySQL with the mobile app's database (`astrotechwealth`) — only needed by `Backend`. Locally this is the portable MySQL 8.4 on port **3307** that the Laravel backend uses

## Services

| Service | Directory | Run command | Port | `.env` required? |
|---|---|---|---|---|
| Backend | `Backend/` | `uvicorn main:app --reload --port 8000` | 8000 | Yes — copy `.env.example` → `.env` (`MYSQL_URL`, JWT secret, Razorpay keys, SMTP, `OTP_DEV_MODE=true`) |
| Astrotechengine (API) | `Astrotechengine/` | `uvicorn app.main:app --reload --port 8001` | 8001 | No |
| Astrotechengine (Gradio UI) | `Astrotechengine/` | `set GRADIO_SERVER_PORT=8011 && python gradio_app.py` | 8011 | No |
| AIBotRAG chatbot | `AIBotRAG/ai_chatbot/` | `uvicorn main:app --reload --port 8002` | 8002 | Yes — copy `.env.example` → `.env` (LLM/embedding provider + API keys) |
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

## MySQL (shared with the mobile app)

The Backend uses the same MySQL database as the Laravel backend in
`C:\Astroway\backend` (port **3307**, database `astrotechwealth`; the PC's own
MySQL80 service on 3306 is unrelated). Set in `Backend/.env`:

```
MYSQL_URL=mysql+aiomysql://astrotechwealth:<url-encoded password>@127.0.0.1:3307/astrotechwealth
OTP_DEV_MODE=true          # OTPs are printed in the Backend console (no SMS locally)
```

Create the website tables once:

```
mysql -h 127.0.0.1 -P 3307 -u astrotechwealth -p astrotechwealth < Backend/db/migrations/001_web_tables.sql
```

### Report email locally

Run an SMTP sink and point the Backend at it:

```
pip install aiosmtpd
python -m aiosmtpd -n -l 127.0.0.1:1025      # prints received mail
```

```
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_ENCRYPTION=none
SMTP_FROM=reports@astrotechwealth.local
```

### Razorpay webhook locally

Set `RAZORPAY_WEBHOOK_SECRET` and expose the Backend (e.g. `ngrok http 8000`),
then add `https://<tunnel>/razorpay/webhook` with events `payment.captured` and
`order.paid` in the Razorpay test dashboard.

## Health checks

- Backend: `GET http://127.0.0.1:8000/`
- Astrotechengine: `GET http://127.0.0.1:8001/health` (if defined) or root
- AIBotRAG: `GET http://127.0.0.1:8002/` or the mounted `/ui` Gradio page
- Panchang: `GET http://127.0.0.1:7860/`
- Frontend: open `http://127.0.0.1:5173/`

## Regression tests

```
cd Backend && python -m pytest tests tajik_varshphal/tests
cd Astrotechengine && python -m pytest tests/
cd Backend/HowisthedayPanchang && python -m pytest tests/
```

No automated tests exist yet for `AIBotRAG` or `Frontend` — known gap, not
covered here.

## Known gaps / notes

- `Astroway/` (the Flutter mobile app) is a separate third-party product
  pointed at its own backend (`astro.diploy.in`) and Firebase project. It is
  not part of this platform's local dev setup.
- The "Astrology Insights for Trading" feature (`/trading-insights` on the
  Frontend, `GET /trading-insights/daily` on Backend) requires
  `Astrotechengine` to be running on port 8001 — Backend proxies to it
  server-side via the `ASTROTECHENGINE_URL` env var. If Astrotechengine isn't
  running, that one feature returns a 503; nothing else is affected.
