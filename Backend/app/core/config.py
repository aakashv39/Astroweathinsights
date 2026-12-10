"""
Central configuration — every environment variable the Backend reads lives here.

Values come from the process environment, with `Backend/.env` loaded first
(see `.env.example`). Import settings from this module instead of calling
os.getenv() elsewhere.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Backend/ — three levels up from Backend/app/core/config.py
BACKEND_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BACKEND_DIR / ".env")

# --- Database ---------------------------------------------------------------
# The website shares the mobile app's MySQL database (Laravel backend), so a
# phone number is one account across app and website. Website-owned tables are
# prefixed `web_` (see Backend/db/migrations/).
# Example: mysql+aiomysql://astrotechwealth:secret@127.0.0.1:3307/astrotechwealth
MYSQL_URL = os.getenv("MYSQL_URL", "")

# --- Auth -------------------------------------------------------------------
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY must be set (see Backend/.env.example). "
        "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
    )
ALGORITHM = "HS256"
# Phone-OTP login: keep website sessions for a week by default.
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60 * 24 * 7))

# --- OTP (MSG91) --------------------------------------------------------------
# Keys are read from the shared `systemflag` table (msg91AuthKey,
# msg91SendOtpTemplateId) like the Laravel backend; these env vars are only a
# fallback when the table has no value.
MSG91_AUTH_KEY = os.getenv("MSG91_AUTH_KEY", "")
MSG91_OTP_TEMPLATE_ID = os.getenv("MSG91_OTP_TEMPLATE_ID", "")
# Local development without MSG91: print the OTP to the server console.
# Never enable in production.
OTP_DEV_MODE = os.getenv("OTP_DEV_MODE", "false").lower() in ("1", "true", "yes")
# Who sends the login SMS, as in the app's Laravel backend: "msg91" (this server sends it)
# or "firebase" (the browser signs in with Firebase phone auth and sends the ID token).
# The admin setting `otpProvider` in `systemflag` wins over this, so app and website switch together.
OTP_PROVIDER = os.getenv("OTP_PROVIDER", "msg91").lower()
# Firebase project of the apps (Laravel services.firebase.projectId).
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "astrotech-partner")
# Tester numbers (no SMS; they accept OTP_TEST_CODE). Same values as Laravel's OTP_TEST_*.
OTP_TEST_NUMBERS = {
    "".join(ch for ch in n if ch.isdigit())
    for n in os.getenv("OTP_TEST_NUMBERS", "").split(",") if n.strip()
}
OTP_TEST_CODE = os.getenv("OTP_TEST_CODE", "111111")

# --- Payments (Razorpay) ----------------------------------------------------
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
# Secret set on the Razorpay dashboard webhook (events: payment.captured, order.paid).
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

# Prices are decided by the server, never by the browser (INR).
PRODUCT_PRICES = {
    "bnn_report": int(os.getenv("BNN_REPORT_PRICE", 999)),
    "varshphal_report": int(os.getenv("VARSHPHAL_REPORT_PRICE", 499)),
    "consultation": int(os.getenv("CONSULTATION_PRICE", 2999)),
}

# --- Email (report delivery) ----------------------------------------------------
# Use the same SMTP account as the Laravel backend's MAIL_* settings.
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
# "ssl" (port 465), "tls" (STARTTLS, port 587) or "none"
SMTP_ENCRYPTION = os.getenv("SMTP_ENCRYPTION", "tls").lower()
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "AstroTech Wealth")

# --- External services ------------------------------------------------------
ASTROTECHENGINE_URL = os.getenv("ASTROTECHENGINE_URL", "http://127.0.0.1:8001")

# --- Reports ----------------------------------------------------------------
REPORTS_DIR = BACKEND_DIR / "generated_reports"

# --- Server -----------------------------------------------------------------
PORT = int(os.getenv("PORT", 8000))

_DEFAULT_CORS_ORIGINS = [
    "https://astrotechwealth.vercel.app",
    "https://www.astrotechwealth.vercel.app",
    "https://astrotechwealth.com",
    "http://astrotechwealth.com",
    "https://www.astrotechwealth.com",
    "http://www.astrotechwealth.com",
    "https://astrotalkinsight.vercel.app",
    "https://astrotalkinsight.com",
    "http://astrotalkinsight.com",
    "https://www.astrotalkinsight.com",
    "http://www.astrotalkinsight.com",
    # Local development
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "https://astroweathinsights-production.up.railway.app",
]
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", ",".join(_DEFAULT_CORS_ORIGINS)).split(",")
    if origin.strip()
]
