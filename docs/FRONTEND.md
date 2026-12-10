# Frontend (`Frontend/`)

React 19 SPA built with Vite 7, Tailwind CSS 4 (`@tailwindcss/vite`), Framer
Motion, Iconify/lucide icons, Axios and React Router 7.

```
npm install
copy .env.example .env
npm run dev        # http://localhost:5173
npm run build      # → dist/
npm run lint
```

## Routes (`src/App.jsx`)

`Navbar`, `Footer` and the floating `Chatbot` render on every page.

| Path | Component(s) | Backend calls |
|---|---|---|
| `/` | `Hero`, `LiveStatsStrip`, `AstroHub`, `Features`, `HowItWorks`, `Pricing` | `Pricing`: `createOrder`, `verifyPayment`, `getReportStatus` (polling), `downloadReport` |
| `/get-started` | `ConsultationForm` | `submitConsultation`, then `generateReport` (PDF blob) |
| `/book-consultancy` | `BookConsultancy` | `createOrder(2999)`, `verifyPayment` |
| `/panchang` | `PanchangPage` | `getPanchangSnapshot`, `getActivityMuhurat` (Panchang service) |
| `/trading-insights` | `TradingInsights` | `getTradingInsights` (Backend → Astrotechengine) |
| `/astro-lab` | `AstroLab` | `astroLabEngines.*` (direct to Astrotechengine) |

Pricing plans (hard-coded in `Pricing.jsx`): Report Generation ₹499, Expert
Consultancy ₹2,999, BNN Report ₹999, Astrology Insights for Trading ₹4,999,
Kundli Matching ₹799.

## API layer (`src/services/api.js`)

The file creates three Axios instances, each with a 60 s timeout to tolerate
cold starts:

| Instance | Base URL | Auth |
|---|---|---|
| `api` | `VITE_API_URL` (default `http://127.0.0.1:8000`) | Adds `Authorization: Bearer <localStorage.token>`; turns `detail` into `error.message` |
| `panchangApi` | `VITE_PANCHANG_API_URL` (default `/panchang-api`) | none |
| `astrotechApi` | `VITE_ASTROTECH_API_URL` (default `/astrotech-api`) | none |

`vite.config.js` proxies `/panchang-api` to `127.0.0.1:7860` and
`/astrotech-api` to `127.0.0.1:8001`, stripping the prefix. These proxies exist
only under `npm run dev`. Production builds must set the two URLs explicitly.

Auth state is just `localStorage.token`. `Navbar.jsx` handles login and signup
modals, calls `getMe` on load, and clears the token on failure. Tokens expire
after 30 minutes, with no refresh.

## Payments

`Pricing.jsx` and `BookConsultancy.jsx` load Razorpay Checkout with
`VITE_RAZORPAY_KEY_ID`. In the success handler they call `verifyPayment`. For
report purchases, `Pricing` then polls `/report-status/{order_id}` until the
status is `ready`, then downloads the PDF.

## Astro Lab

`AstroLab.jsx` is an internal test bench. A table at the top of the file maps
each button to an `astroLabEngines` function. To add an engine, add a function
in `api.js` and an entry in that table. The Advanced Aspects and KP Intraday
views have dedicated renderers with their own date picker.

## Environment (`Frontend/.env`)

| Var | Purpose |
|---|---|
| `VITE_API_URL` | Backend base URL |
| `VITE_ASTROTECH_API_URL` | Astrotechengine base URL (production) |
| `VITE_PANCHANG_API_URL` | Panchang service base URL (production) |
| `VITE_RAZORPAY_KEY_ID` | Razorpay **public** key id |

No tests exist for the frontend.
