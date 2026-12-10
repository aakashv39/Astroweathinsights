# Architecture

AstroTech Wealth is a monorepo of independent services. The React frontend talks
to three HTTP backends; only the main **Backend** holds user data.

```mermaid
flowchart LR
    FE["Frontend<br/>React + Vite<br/>:5173"]
    BE["Backend<br/>FastAPI<br/>:8000"]
    ATE["Astrotechengine<br/>FastAPI 'Astro Quant Engine'<br/>:8001"]
    PAN["HowisthedayPanchang<br/>(external repo)<br/>:7860"]
    DB[("MySQL<br/>astrotechwealth<br/>(shared with mobile app)")]
    LAR["Laravel backend<br/>(mobile apps)"]
    RZP["Razorpay"]
    MAIL["SMTP"]

    FE -- "auth, payments, reports,<br/>consultation, /chat" --> BE
    FE -- "/astrotech-api/* (Astro Lab, no auth)" --> ATE
    FE -- "/panchang-api/* (Panchang page)" --> PAN
    BE -- "GET /predict/daily<br/>(trading insights proxy)" --> ATE
    BE --> DB
    LAR --> DB
    BE --> RZP
    RZP -- "webhook" --> BE
    BE -- "report PDF" --> MAIL
    FE -- "Checkout modal" --> RZP
```

## Services

| Service | Path | Role | State |
|---|---|---|---|
| Frontend | `Frontend/` | Marketing site + product pages (React 19, Vite 7, Tailwind 4) | Active |
| Backend | `Backend/` | Phone-OTP auth, payments, consultations, paid BNN + Tajik Varshaphal PDF reports (emailed), trading-insights proxy. Uses the mobile app's MySQL | Active |
| Astrotechengine | `Astrotechengine/` | Rule-based "market astrology" engines (Teji/Mandi scoring, SBC, KP, aspects…) + Gradio test UI | Active |
| HowisthedayPanchang | `Backend/HowisthedayPanchang` | Panchang & Muhurat API used by `/panchang` | **Git submodule-style link; contents not in this repo** |
| AIBotRAG | `AIBotRAG/ai_chatbot` | Intended RAG chatbot | **Linked repo, not in this repo; not wired up** — the frontend chatbot calls Backend `/chat`, which is a keyword stub |
| Tajik Varshaphal engine | `Backend/tajik_varshphal/` | Annual report calculation + PDF package, imported by Backend | Active (part of Backend) |
| Bhrigu Nandi Nadi | `Backend/Brighu-Nandi-Nadi/` | BNN chart/script/prediction app (FastAPI + Gradio). `full_report.py` is imported by the Backend's paid-order job | Active (own app + used by Backend) |
| Astroway | `Astroway/`, `Astroway.zip` | Flutter customer/partner apps + Laravel backend (runs from `C:\Astroway`, outside this repo) | Shares its MySQL database with the Backend |

`AIBotRAG/ai_chatbot` and `Backend/HowisthedayPanchang` are
recorded as gitlinks (mode `160000`) with no `.gitmodules` file, so a fresh
clone gets empty directories. Obtain them from their own repositories.

## Key flows

### 1. Report purchase (Pricing page: BNN ₹999, Varshaphal ₹499)

```mermaid
sequenceDiagram
    participant U as User / Pricing.jsx
    participant BE as Backend
    participant R as Razorpay
    participant DB as MySQL
    participant M as SMTP
    U->>BE: POST /auth/otp/send, /auth/otp/verify (if not signed in)
    U->>BE: POST /create-order {product, birth_details, delivery_email} (JWT)
    BE->>R: order.create (server-side price)
    BE->>DB: insert web_orders (status=created, report_status=pending)
    BE-->>U: Razorpay order
    U->>R: Checkout modal, user pays
    par browser
        U->>BE: POST /verify-payment
    and server-to-server
        R->>BE: POST /razorpay/webhook (payment.captured)
    end
    BE->>DB: created→paid (first confirmation only)
    BE-)BE: report job: generating → ready (PDF in generated_reports/)
    BE->>M: email with PDF attached
    BE->>DB: report_status=emailed (or failed)
    loop poll
        U->>BE: GET /report-status/{order_id}
    end
```

The email goes out even if the customer closes the tab after paying (webhook).
`GET /report/{order_id}/download` is a fallback if delivery fails.

### 2. Birth details form (`/get-started` → ConsultationForm)

Saves the form via `POST /consultation` (table `web_consultations`), then sends
the user to the Pricing section to buy a report. There is no free report path.

### 3. Expert consultancy booking (`/book-consultancy`)

Product `consultation` (₹2,999, server-side price): `createOrder` → Razorpay
checkout → `verifyPayment`. No report is generated.

### 4. Trading insights (`/trading-insights`)

Frontend → Backend `GET /trading-insights/daily` (JWT) → Backend proxies to
Astrotechengine `GET /predict/daily` using `ASTROTECHENGINE_URL`. Returns 503 if
the engine is down.

### 5. Astro Lab (`/astro-lab`)

Debug/testing tool. The frontend calls Astrotechengine **directly** through the
`/astrotech-api` prefix (Vite dev proxy → `:8001`, or `VITE_ASTROTECH_API_URL`
in production). No auth.

### 6. Panchang (`/panchang`)

Frontend → `/panchang-api/api/muhurat/panchang-snapshot` and
`/api/muhurat/activity-evaluate` (Vite proxy → `:7860`, or
`VITE_PANCHANG_API_URL`).

## Deployment

| Service | Target | Config |
|---|---|---|
| Backend | Railway | Root `Procfile` (`cd Backend && uvicorn main:app`) and root `requirements.txt` (exists only so Railway detects Python; `Backend/requirements.txt` is the source of truth) |
| Astrotechengine | Railway (separate service) | `Astrotechengine/Procfile` — note it hard-codes port `8000` rather than `$PORT` |
| Frontend | Vercel | Set `VITE_API_URL`, `VITE_ASTROTECH_API_URL`, `VITE_PANCHANG_API_URL`, `VITE_RAZORPAY_KEY_ID`. The `/…-api` prefixes only work under the Vite dev server, so the production URLs must be set explicitly. |

Allowed CORS origins are hard-coded in `Backend/app/core/config.py` and can be overridden
with the comma-separated `CORS_ORIGINS` env var.
