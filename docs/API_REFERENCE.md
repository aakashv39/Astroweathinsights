# API Reference

Generated from the route definitions in code. For live request/response schemas,
open `/docs` on any running FastAPI service.

## Backend

Base: `VITE_API_URL` (local `http://127.0.0.1:8000`). 🔒 = requires `Authorization: Bearer <jwt>`.

| Method | Path | Auth | Body / params | Returns |
|---|---|---|---|---|
| GET | `/` | | | `{message}` |
| GET | `/health` | | | `{status: "healthy"}` |
| POST | `/auth/otp/send` | | `{countryCode="+91", contactNo}` | `{status: "sent"}`. 429 if asked again within 30 s or more than 5 times per hour |
| POST | `/auth/otp/verify` | | `{countryCode, contactNo, otp}` | `{access_token, token_type, user}`. Creates the customer in the shared `users` table on first login; 403 for partner numbers |
| GET | `/users/me` | 🔒 | | `User` |
| POST | `/create-order` | 🔒 | `{product: bnn_report / varshphal_report / consultation, birth_details?, delivery_email?}` | Razorpay order. **Price is set by the server.** Report products need `birth_details` (`BnnBirthDetails` / `ReportRequest`) and an email |
| POST | `/verify-payment` | | `{razorpay_order_id, razorpay_payment_id, razorpay_signature}` | `{status, message, order_id, product, delivery_email}`. Starts the report job (once) |
| POST | `/razorpay/webhook` | Razorpay signature | Razorpay event (`payment.captured`, `order.paid`) | `{status: "ok"}`. Same effect as verify, without the browser |
| GET | `/report-status/{order_id}` | 🔒 owner | | `{order_id, product, payment_status, report_status, delivery_email, error}` |
| GET | `/report/{order_id}/download` | 🔒 owner | | PDF (fallback to the email). 403 if unpaid, 409 if not built yet |
| GET | `/geocode?q=` | | place text (2–120 chars) | `[{name, lat, lon}]` (Nominatim, cached) |
| POST | `/consultation` | 🔒 | `ConsultationCreate` (first/last name, birth month/day/year/hour/minutes/period, gender, current_residence, place_of_birth) | `{status, id}` |
| GET | `/trading-insights/daily` | 🔒 | | Astrotechengine `/predict/daily` payload. Returns 503 if the engine is down |
| POST | `/chat` | | `{query}` | `{reply}` (keyword stub) |

`BnnBirthDetails` (product `bnn_report`):
```json
{ "client_name": "Test User", "year": 1986, "month": 11, "day": 16, "hour": 10, "minute": 45,
  "timezone_offset": 5.5, "latitude": 32.7266, "longitude": 74.857, "place_name": "Jammu" }
```

`ReportRequest` (product `varshphal_report`):
```json
{ "birth_date": "1995-05-15", "birth_time": "14:30", "lat": 28.6139, "lon": 77.209,
  "timezone": "+05:30", "target_year": 2025, "client_name": "Test User" }
```

## Astrotechengine

Base: local `http://127.0.0.1:8001`. None of its endpoints require auth.
`date` is an optional `YYYY-MM-DD` and defaults to the current time in Mumbai.

| Method | Path | Params / body |
|---|---|---|
| GET | `/` | |
| GET | `/astro/d1d9` | `date` |
| GET | `/predict/daily` | `date` (master score) |
| GET | `/nakshatra/calculate` | `longitude` |
| GET | `/tithi/calculate` | `sun_degree`, `moon_degree` |
| POST | `/rashi/classify` | `RashiRequest` |
| POST | `/aspect/calculate` | `AspectRequest` |
| POST | `/combust/check` | `CombustRequest` |
| GET | `/navansh/calculate` | `longitude` |
| POST | `/navansh/barguttam` | `NavanshRequest` |
| GET | `/sbc/calculate` | `date` |
| GET | `/sbc/grid` | `date` |
| GET | `/yog/pap-khatri` | `date` |
| GET | `/budh/evaluate` | `date` |
| GET | `/rashi-parivartan/calculate` | `date` |
| GET | `/debug/nakshatra`, `/debug/tithi`, `/debug/rashi`, `/debug/combust`, `/debug/aspects`, `/debug/navansh`, `/debug/reversal` | `date` |
| GET | `/debug/shar-parivartan` | `date` |
| GET | `/debug/shar-parivartan/upcoming` | `date`, window params |
| GET | `/debug/shar-parivartan/all-crossings` | `date`, `days` (frontend uses 45) |
| GET | `/debug/kp-intraday` | `date` |
| GET | `/debug/aspects-advanced` | `date` |
| GET | `/debug/hora`, `/debug/sector`, `/debug/yearly-view` | `date` |

Request models are defined in `Astrotechengine/app/models/schemas.py`.

## HowisthedayPanchang (external)

Used by the frontend only: `POST /api/muhurat/panchang-snapshot` and
`POST /api/muhurat/activity-evaluate`. The service's source is not in this
repository.
