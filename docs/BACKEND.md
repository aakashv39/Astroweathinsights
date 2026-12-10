# Backend (`Backend/`)

FastAPI service for accounts (phone OTP), payments, consultations, and the paid
**Bhrigu Nandi Nadi** and **Tajik Varshaphal** PDF reports (generated right after
payment and emailed). Data lives in the **mobile app's MySQL database**, shared
with the Laravel backend. The app is built in
`app/main.py`; `Backend/main.py` is a one-line shim so `uvicorn main:app`
(root `Procfile`) keeps working.

## Layout

```
Backend/
├── main.py                  Entrypoint shim → app.main:app
├── app/                     Platform application (shared by all report engines)
│   ├── main.py              FastAPI app: UTF-8 stdout fix, CORS, global error handler, router mounting
│   ├── core/
│   │   ├── config.py        ALL environment variables / settings (loads Backend/.env once)
│   │   └── security.py      JWT (HS256, sub=users.id, 7 days), get_current_user dependency
│   ├── db/
│   │   └── mysql.py         SQLAlchemy Core (async) engine + table definitions
│   ├── schemas/             Pydantic v2 models, re-exported from app.schemas
│   │   ├── user.py          User, Token, OtpSend, OtpVerify
│   │   ├── payment.py       OrderCreate (product, birth_details, delivery_email), PaymentVerify
│   │   ├── report.py        ReportRequest (Varshphal), BnnBirthDetails, ReportStatusResponse
│   │   └── consultation.py  ConsultationCreate
│   ├── services/
│   │   ├── users.py         Customers in the shared `users` table (created like the app does)
│   │   ├── otp.py           Phone OTP: generate, store HMAC, send via MSG91, verify
│   │   ├── orders.py        web_orders: server-side price, idempotent mark-paid
│   │   ├── payments.py      Razorpay order creation, payment + webhook signature checks
│   │   ├── report_jobs.py   Post-payment job: build PDF -> email it (DB + engine glue)
│   │   ├── bnn_engine.py    Bridge to Brighu-Nandi-Nadi/full_report.py
│   │   └── mailer.py        SMTP email with PDF attachment
│   └── api/routes/          One APIRouter per domain
│       ├── health.py        GET /, GET /health
│       ├── auth.py          POST /auth/otp/send, POST /auth/otp/verify, GET /users/me
│       ├── payments.py      POST /create-order, POST /verify-payment, POST /razorpay/webhook
│       ├── reports.py       GET /report-status/{id}, GET /report/{id}/download
│       ├── geocode.py       GET /geocode?q= (birth-place search, Nominatim proxy)
│       ├── consultations.py POST /consultation
│       ├── trading.py       GET /trading-insights/daily (Astrotechengine proxy)
│       └── chat.py          POST /chat (keyword stub)
├── db/migrations/           SQL for the website-owned `web_*` tables (apply by hand)
├── tests/test_web_flow.py   Platform tests (OTP login, pricing, paid-once, delivery) on SQLite
├── generated_reports/       PDFs written by the post-payment job (git-ignored)
├── Brighu-Nandi-Nadi/       Bhrigu Nandi Nadi report app (separate package, own README);
│                            full_report.py is what the paid-order job imports
└── tajik_varshphal/         Tajik Varshaphal report engine (pure calculation, no DB/HTTP)
    ├── config/settings.py   Ayanamsa, Rahu type and speed ranks used by ephemeris.py
    ├── tests/test_doc_engine.py  Regression tests (document worked examples + Jagannatha Hora values)
    └── core/                Astrology calculation pipeline — follows "Tajik VarshPhal_final.docx"
        ├── chart.py, planets.py     Chart / Planet data classes
        ├── ephemeris.py             compute_chart(): natal or solar-return chart, Lahiri, lagna, vargas
        ├── meeus_backend.py         Pure-Python ephemeris fallback (PyMeeus) when pyswisseph can't load
        ├── dignity.py               Shared tables: lords, exaltation, friendship, Hudda, orbs, day/night
        ├── panch_vargiya.py         Panch-Vargiya Bala, VB = Z / 4, document bands (Class 2)
        ├── harsh_bala.py            Harsha Bala — four factors (Class 2)
        ├── muntha.py                Muntha sign (Class 1)
        ├── varshesh.py              Lord of the Year from the five office-bearers (Class 3)
        ├── aspects.py               Tajik aspects + deeptansh, "connection" helpers (Class 1–2)
        ├── yogas.py                 The 16 Tajik yogas (Classes 4–7)
        ├── sahama.py                Sahams with the +30° rule (Class 8)
        ├── sahama_analysis.py       Saham strength and timing windows (Class 8)
        ├── doc_rules.py             Moon, Muntha/Munthesh/Varshesh readings, checklist, Class 10 indications
        └── report/
            ├── report_service.py    build_report() + run_report_pipeline(): the end-to-end entry point
            ├── pdf_generator.py     ReportLab PDF, sections in document order
            └── theme.py             Shared look (same palette and components as the BNN report)
```

### Layering rules

- **`app/api/routes`** handle HTTP only. They call `app/services`, `app/db` and the engines.
- **`app/services`** hold business logic and third-party integrations (Razorpay, MSG91, SMTP, background jobs).
- **`app/db/mysql.py`** defines every table the website touches. Use it as `async with mysql.begin() as conn: await conn.execute(select(mysql.web_orders)...)`.
- **Laravel owns the shared schema.** Never create or alter `users`, `user_roles`, `user_device_details` or `systemflag` from Python; website tables are prefixed `web_` and their DDL lives in `db/migrations/`.
- **`app/core/config.py`** is the only module that reads environment variables.
- **Report engines** (`tajik_varshphal/`, `Brighu-Nandi-Nadi/`) are pure calculation packages. They must not import from `app/`. The platform calls them, never the other way round.

### Adding things

- **A new endpoint:** add a function to the matching `app/api/routes/*.py`. For a new domain, create a router module and add it to the `include_router` loop in `app/main.py`.
- **A new setting:** add it to `app/core/config.py` and `Backend/.env.example`.
- **A new table:** add a `web_*` table to `app/db/mysql.py` **and** a new numbered SQL file in `db/migrations/`, then apply it to every environment.
- **A new paid product:** add its price to `PRODUCT_PRICES` (config), the `Product` literal (`schemas/payment.py`), and, for a report, `REPORT_PRODUCTS` (`services/orders.py`) plus a branch in `report_jobs._build_pdf`.
- **A new report engine:** create its own package under `Backend/`, and wire it in through a service in `app/services/`.

## Ephemeris backend

`tajik_varshphal/core/ephemeris.py::get_ephemeris_backend()` picks the
astronomy library once per process and logs it (`[ephemeris] backend: …`):

1. **pyswisseph** (Swiss Ephemeris), when it imports. This is the normal case and is what Railway uses.
2. **`meeus_backend.py`**, a pure-Python adapter over PyMeeus with the same API subset, used when pyswisseph isn't installed or its compiled DLL is blocked (for example by Windows Smart App Control). Tested against Swiss Ephemeris on a real chart, all planets agree within 0.5′, the Lagna within 0.01′, and the solar-return time within 10 s. It is about 50× slower (around 35 s per report).

Planet positions are requested with `FLG_SPEED`. Without it, Swiss Ephemeris
returns a speed of 0, and retrograde would never be detected.

## Report pipeline

`tajik_varshphal/core/report/report_service.py::run_report_pipeline(birth_date, birth_time, lat, lon, timezone, target_year, client_name, output_path=None, place_name=None) -> str`

**Source of truth:** `Tajik VarshPhal_final.docx` at the repo root (class notes,
Classes 1–10). Every module docstring cites the class it implements.

1. `compute_chart` twice: the natal chart, then the Varsh chart (`solar_return_year=target_year`).
2. Day/night: the Sun above the horizon at Varsh Pravesh, using exact degrees (`dignity.is_day_chart`).
3. Muntha = natal Lagna + completed years; Munthesh = its lord.
4. Panch-Vargiya Bala (VB = Z / 4) and Harsha Bala (four factors).
5. Varshesh from the five office-bearers. A candidate must aspect the Lagna and have VB ≥ 5. The Moon exceptions apply, the Munthesh is the fallback, and ties go to the planet holding more offices.
6. Tajik aspects (2/12 and 6/8 are no aspect), the 16 yogas, and Lagnesh–Karesh yogas for every house.
7. Sahams with strength (natal confirmation included) and activation windows.
8. `doc_rules.evaluate`: the Moon (Class 7), Muntha/Munthesh/Varshesh readings and checklist (Class 9), and the important indications (Class 10).
9. `export_pdf(path, report)`.

`build_report()` returns the structured `report` dict without rendering, which is useful for tests or a future API.

Out of scope for now: transit rules, MD/AD (Vimshottari/Mudda dasha) rules, Ashtakavarga, and the Tri-pati Adi Chakra. The notes don't give enough to compute the Mudda-dasha start or the chakra placement.

The pipeline is synchronous and CPU-bound. The post-payment job runs it via
`asyncio.to_thread` (at most two report builds at once). There is no free
generation endpoint: reports are only built for paid orders.

### Adding a rule from the notes

Add a check to `doc_rules.evaluate()` that appends
`_f(topic, tone, title, text, "Class N")`. The `Ctx` helpers cover what the
notes use most often:

- `c.h(planet)`, `c.lord(house)`: houses and lords in the Varsh chart. `c.nh` and `c.nlord` do the same for the natal chart.
- `connected(...)`: conjunction or Tajik aspect within deeptansh.
- `c.influence(house, group)`: planets from a group placed in, or aspecting, a house.
- `c.strong(p)`, `c.weak(p)`, `c.malefic_link(p)`, `c.point_link(p, saham_lon)`.

Topics listed in `pdf_generator.INDICATION_TOPICS` appear under "Annual Indications".

## Data

The website uses the mobile app's MySQL database (`MYSQL_URL`), so one phone
number is one account in the app and on the website.

| Table | Owner | Used for |
|---|---|---|
| `users` | Laravel | Customers. OTP login finds the row by `contactNo`; a new customer gets `password=bcrypt('dummy@123')` and `referral_token=REF...` exactly like `UserController::addAppUser` |
| `user_roles` | Laravel | roleId 3 = customer. A number that only has other roles (astrologer, admin) is refused |
| `user_device_details` | Laravel | One row (appId 1) created with a new customer, as the app does |
| `systemflag` | Laravel | Read-only: `msg91AuthKey`, `msg91SendOtpTemplateId` |
| `web_orders` | website | `order_id` (Razorpay), `user_id`, `product`, `amount` (server price), `status` (`created`/`paid`), `birth_details` JSON, `delivery_email`, `report_status` (`not_applicable`/`pending`/`generating`/`ready`/`emailed`/`failed`), `report_path`, `report_error` |
| `web_otp_codes` | website | HMAC of each OTP, expiry (5 min), attempts (max 5) |
| `web_consultations` | website | `/consultation` form submissions |

## Paid report flow

1. `POST /create-order {product, birth_details, delivery_email}` -> price from `PRODUCT_PRICES`, Razorpay order, `web_orders` row (`report_status=pending`).
2. Payment is confirmed by **either** `POST /verify-payment` (browser) **or** `POST /razorpay/webhook` (`payment.captured` / `order.paid`). `orders.mark_paid` flips `created->paid` atomically; only that call schedules the job, so the report is built once.
3. `report_jobs.generate_and_deliver` claims `pending->generating`, builds the PDF (BNN about 10 s), stores it in `generated_reports/`, then emails it (one retry) -> `emailed`, or `failed` with `report_error`.
4. On startup, paid orders left in `pending`/`generating` are re-queued. To retry a `failed` order, set its `report_status` back to `pending` and restart the backend.

## My reports

`GET /my-reports` lists the signed-in user's paid report orders from `web_orders`, newest first. App purchases (wallet, `order_id` starting `app_`) live in the same table, so they appear too (`source: app`), and `GET /report/{order_id}/download` serves their PDF from Laravel's storage. App orders are built only by the Laravel queue (`GenerateReportJob`, wallet refund on failure): this backend never claims or re-queues them.

## Auth

- The SMS provider follows the shared admin setting `otpProvider` (`firebase` | `msg91`, fallback `OTP_PROVIDER`), exactly like the app. `GET /auth/otp/config` -> `{provider}`. MSG91 stays configured either way, so switching back needs no deploy.
- Firebase: the browser runs Firebase phone auth (project `FIREBASE_PROJECT_ID`, invisible reCAPTCHA), then `POST /auth/firebase/verify {countryCode, contactNo, idToken}`. The ID token is checked against Google's keys (RS256, aud/iss = project) and its `phone_number` must equal the number being logged in.
- Continue with Google (same as the app): the browser signs in with Google through Firebase (popup), then `POST /auth/google/verify {idToken}`. The token must carry an email Google has verified (the rule of Laravel's `FirebaseIdToken::emailFor`). The customer is found by that email (case-insensitive), or created like the app does (email set, no phone). A partner account with that email gets 403. The button shows only when `VITE_FIREBASE_API_KEY` and `VITE_FIREBASE_APP_ID` are set.
- Tester numbers (`OTP_TEST_NUMBERS`) never get an SMS and accept `OTP_TEST_CODE`; `POST /auth/otp/check` tells the login screen to use the code flow for them.
- `POST /auth/otp/send {countryCode, contactNo}` -> 6-digit OTP via MSG91 (30 s resend cooldown, 5 per hour). With `OTP_DEV_MODE=true` and no MSG91 key, the OTP is printed to the server console instead.
- `POST /auth/otp/verify {countryCode, contactNo, otp}` -> `{access_token, token_type, user}`; creates the customer on first login.
- Tokens are HS256 JWTs with `sub=<users.id>` and `aud=web`, valid for `ACCESS_TOKEN_EXPIRE_MINUTES` (7 days). They are separate from the app's Laravel JWTs.
- `SECRET_KEY` is required; the module raises at import if it is missing.

## Environment variables (`Backend/.env`)

| Var | Required | Default / notes |
|---|---|---|
| `SECRET_KEY` | yes | JWT signing key |
| `MYSQL_URL` | yes | `mysql+aiomysql://user:pass@host:port/astrotechwealth` (the app's DB; URL-encode the password) |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | for payments | |
| `RAZORPAY_WEBHOOK_SECRET` | for payments | Secret of the dashboard webhook -> `https://<backend>/razorpay/webhook` |
| `BNN_REPORT_PRICE`, `VARSHPHAL_REPORT_PRICE`, `CONSULTATION_PRICE` | no | 999 / 499 / 2999 INR |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_ENCRYPTION`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_FROM_NAME` | for report email | Same account as Laravel's `MAIL_*` |
| `MSG91_AUTH_KEY`, `MSG91_OTP_TEMPLATE_ID` | no | Fallbacks; normally read from `systemflag` |
| `OTP_DEV_MODE` | no | `true` prints OTPs to the console when MSG91 isn't configured. Never in production |
| `OTP_PROVIDER` | no | `msg91`; the `otpProvider` admin setting overrides it |
| `FIREBASE_PROJECT_ID` | no | `astrotech-partner` (the apps' Firebase project) |
| `OTP_TEST_NUMBERS`, `OTP_TEST_CODE` | no | Same values as Laravel's; testers get no SMS |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | 10080 (7 days) |
| `ASTROTECHENGINE_URL` | for trading insights | `http://127.0.0.1:8001` |
| `CORS_ORIGINS` | no | Comma-separated; overrides the hard-coded list |
| `PORT` | no | 8000 (only used by `python main.py`) |

All of these are read in `app/core/config.py`.

## Run & test

```
cd Backend
python -m venv .venv && .venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then fill in SECRET_KEY, MYSQL_URL, SMTP_*, Razorpay
mysql -h 127.0.0.1 -P 3307 -u astrotechwealth -p astrotechwealth < db/migrations/001_web_tables.sql
uvicorn main:app --reload --port 8000
python -m tajik_varshphal.core.report.report_service   # standalone sample PDF
python -m pytest tests tajik_varshphal/tests
```

## Known issues

1. *(Fixed.)* A stand-in `Backend/swisseph.py` used to shadow the real pyswisseph, so reports used approximate positions (Mercury could land 120° from the Sun). It has been removed and replaced by the backend selection described above.
2. *(Fixed.)* The old Tajik tests targeted removed APIs; `tajik_varshphal/tests/test_doc_engine.py` replaces them.
3. `/chat` is a keyword stub, not an AI model.
4. *(Fixed.)* `/generate-report` (free, synchronous) has been removed; reports are paid-only.
5. Generated PDFs are stored on local disk (`generated_reports/`), which is ephemeral on Railway. They are emailed immediately, so the disk copy is only the download fallback.
6. Startup re-queueing assumes a single backend process; run one worker (or move jobs to a queue) before scaling out.
