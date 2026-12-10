"""
Phone OTP for website login, like the mobile app: either Firebase phone auth (the browser
sends the SMS and we check the Firebase ID token) or MSG91 (this server sends the code),
chosen by the shared admin setting `otpProvider`. Tester numbers accept OTP_TEST_CODE.

With MSG91 the OTP is generated and checked here. Only an HMAC of it is stored
(table `web_otp_codes`). MSG91 keys come from the shared `systemflag` table so
they are configured in one place (the Laravel admin panel).
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import time
from datetime import timedelta
from typing import Optional

import httpx
from fastapi import HTTPException
from jose import jwt
from sqlalchemy import func, select, update

from app.core.config import (FIREBASE_PROJECT_ID, MSG91_AUTH_KEY, MSG91_OTP_TEMPLATE_ID,
                             OTP_DEV_MODE, OTP_PROVIDER, OTP_TEST_CODE, OTP_TEST_NUMBERS,
                             SECRET_KEY)
from app.db import mysql

log = logging.getLogger(__name__)

OTP_TTL = timedelta(minutes=5)
MAX_ATTEMPTS = 5
RESEND_COOLDOWN = timedelta(seconds=30)
MAX_SENDS_PER_HOUR = 5
MSG91_FLOW_URL = "https://control.msg91.com/api/v5/flow"


def _phone_key(country_code: str, contact_no: str) -> str:
    return country_code.lstrip("+") + contact_no


def _hash(phone: str, otp: str) -> str:
    return hmac.new(SECRET_KEY.encode(), f"{phone}:{otp}".encode(), hashlib.sha256).hexdigest()


def is_test_number(contact_no: str) -> bool:
    return bool(OTP_TEST_NUMBERS) and "".join(ch for ch in contact_no if ch.isdigit()) in OTP_TEST_NUMBERS


async def provider() -> str:
    """'msg91' or 'firebase'. The admin setting `otpProvider` (shared with the app) wins over
    OTP_PROVIDER, so the provider switches without a deploy. MSG91 stays usable either way."""
    async with mysql.begin() as conn:
        flag = (await conn.execute(
            select(mysql.systemflag.c.value).where(mysql.systemflag.c.name == "otpProvider")
        )).scalar()
    value = (flag or "").strip().lower() or OTP_PROVIDER
    return "firebase" if value == "firebase" else "msg91"


# ── Firebase phone auth ───────────────────────────────────────────────────────
# Same checks as the Laravel backend (App\Helpers\FirebaseIdToken + OtpService::verifyFirebase).
FIREBASE_JWKS_URL = "https://www.googleapis.com/service_accounts/v1/jwk/securetoken@system.gserviceaccount.com"
_JWKS_TTL = 3600
_jwks_cache: dict = {"keys": None, "at": 0.0}


async def _firebase_keys(refresh: bool = False) -> list[dict]:
    now = time.monotonic()
    if refresh or not _jwks_cache["keys"] or now - _jwks_cache["at"] > _JWKS_TTL:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(FIREBASE_JWKS_URL)
        resp.raise_for_status()
        keys = resp.json().get("keys") or []
        if not keys:
            raise RuntimeError("No Firebase signing keys")
        _jwks_cache.update(keys=keys, at=now)
    return _jwks_cache["keys"]


async def _firebase_claims(id_token: str) -> Optional[dict]:
    """Claims of a valid Firebase ID token for our project, else None."""
    id_token = (id_token or "").strip()
    if not id_token or not FIREBASE_PROJECT_ID:
        return None
    try:
        kid = jwt.get_unverified_header(id_token).get("kid")
        keys = await _firebase_keys()
        key = next((k for k in keys if k.get("kid") == kid), None)
        if key is None:  # Google rotated its keys since we cached them
            key = next((k for k in await _firebase_keys(refresh=True) if k.get("kid") == kid), None)
        if key is None:
            return None
        claims = jwt.decode(
            id_token, key, algorithms=["RS256"], audience=FIREBASE_PROJECT_ID,
            issuer=f"https://securetoken.google.com/{FIREBASE_PROJECT_ID}",
            options={"leeway": 60},
        )
    except Exception as exc:  # forged, expired, wrong project, key fetch failed
        log.info("Firebase ID token rejected: %s", exc)
        return None
    return claims if claims.get("sub") else None


async def verify_firebase(country_code: str, contact_no: str, id_token: str) -> None:
    """Raise HTTPException(400) unless the Firebase ID token proves this phone number."""
    claims = await _firebase_claims(id_token)
    phone = "".join(ch for ch in str((claims or {}).get("phone_number", "")) if ch.isdigit())
    if not phone or phone != _phone_key(country_code, contact_no):
        raise HTTPException(status_code=400,
                            detail="Could not verify your mobile number. Please request a new OTP.")


async def verify_google(id_token: str) -> dict:
    """Email (lower case) and display name from a Firebase ID token of a Google sign-in.

    Same rule as Laravel's FirebaseIdToken::emailFor (the app's "Continue with Google"):
    the token must be valid for our project and carry an email Google has verified.
    """
    claims = await _firebase_claims(id_token)
    email = str((claims or {}).get("email") or "").strip().lower()
    if not email or not (claims or {}).get("email_verified"):
        raise HTTPException(status_code=400, detail="Could not verify your Google account. Please try again.")
    return {"email": email, "name": str(claims.get("name") or "").strip()[:100]}


# ── MSG91 (server-generated code) ─────────────────────────────────────────────

async def _msg91_keys() -> tuple[str, str]:
    async with mysql.begin() as conn:
        rows = (await conn.execute(
            select(mysql.systemflag.c.name, mysql.systemflag.c.value)
            .where(mysql.systemflag.c.name.in_(("msg91AuthKey", "msg91SendOtpTemplateId")))
        )).all()
    flags = {r.name: (r.value or "").strip() for r in rows}
    return (flags.get("msg91AuthKey") or MSG91_AUTH_KEY,
            flags.get("msg91SendOtpTemplateId") or MSG91_OTP_TEMPLATE_ID)


async def _deliver(phone: str, otp: str) -> None:
    auth_key, template_id = await _msg91_keys()
    if not (auth_key and template_id):
        if OTP_DEV_MODE:
            print(f"[OTP_DEV_MODE] OTP for +{phone}: {otp}")
            return
        raise HTTPException(status_code=503, detail="SMS service is not configured. Please try again later.")

    # Same payload as the Laravel backend (AstrologerController::sendOtpMobileEmail).
    payload = {
        "template_id": template_id,
        "short_url": "0",
        "realTimeResponse": "1",
        "recipients": [{"mobiles": phone, "otp": otp}],
    }
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(MSG91_FLOW_URL, json=payload,
                                     headers={"authkey": auth_key, "accept": "application/json"})
        data = resp.json()
    except Exception as exc:  # network / JSON errors
        log.warning("MSG91 send failed: %s", exc)
        raise HTTPException(status_code=502, detail="Could not send OTP. Please try again.")
    if data.get("type") != "success":
        log.warning("MSG91 rejected OTP send: %s", data)
        raise HTTPException(status_code=502, detail="Could not send OTP. Please try again.")


async def send_otp(country_code: str, contact_no: str) -> None:
    if is_test_number(contact_no):
        return  # testers type OTP_TEST_CODE; no SMS is sent
    phone = _phone_key(country_code, contact_no)
    now = mysql.utcnow()

    async with mysql.begin() as conn:
        last = (await conn.execute(
            select(func.max(mysql.web_otp_codes.c.created_at)).where(mysql.web_otp_codes.c.phone == phone)
        )).scalar()
        if last and now - last < RESEND_COOLDOWN:
            raise HTTPException(status_code=429, detail="Please wait a few seconds before requesting another OTP.")
        sent_last_hour = (await conn.execute(
            select(func.count()).select_from(mysql.web_otp_codes).where(
                mysql.web_otp_codes.c.phone == phone,
                mysql.web_otp_codes.c.created_at > now - timedelta(hours=1))
        )).scalar()
        if sent_last_hour >= MAX_SENDS_PER_HOUR:
            raise HTTPException(status_code=429, detail="Too many OTP requests. Please try again later.")

        otp = f"{secrets.randbelow(1_000_000):06d}"
        # A new code replaces any earlier unused one.
        await conn.execute(update(mysql.web_otp_codes)
                           .where(mysql.web_otp_codes.c.phone == phone,
                                  mysql.web_otp_codes.c.consumed_at.is_(None))
                           .values(consumed_at=now))
        await conn.execute(mysql.web_otp_codes.insert().values(
            phone=phone, otp_hash=_hash(phone, otp), attempts=0,
            expires_at=now + OTP_TTL, created_at=now))

    await _deliver(phone, otp)


async def verify_otp(country_code: str, contact_no: str, otp: str) -> None:
    """Raise HTTPException(400) unless `otp` is the current code for this phone."""
    invalid = HTTPException(status_code=400, detail="Invalid or expired OTP.")
    if is_test_number(contact_no):
        if not hmac.compare_digest(otp, OTP_TEST_CODE):
            raise invalid
        return
    phone = _phone_key(country_code, contact_no)
    now = mysql.utcnow()

    # Decide inside the transaction, raise after it commits (raising inside
    # mysql.begin() would roll back the failed-attempt counter).
    ok = False
    async with mysql.begin() as conn:
        row = (await conn.execute(
            select(mysql.web_otp_codes)
            .where(mysql.web_otp_codes.c.phone == phone,
                   mysql.web_otp_codes.c.consumed_at.is_(None),
                   mysql.web_otp_codes.c.expires_at > now)
            .order_by(mysql.web_otp_codes.c.id.desc())
            .limit(1)
        )).first()
        if row is not None and row.attempts < MAX_ATTEMPTS:
            if hmac.compare_digest(row.otp_hash, _hash(phone, otp)):
                consumed = await conn.execute(update(mysql.web_otp_codes)
                                              .where(mysql.web_otp_codes.c.id == row.id,
                                                     mysql.web_otp_codes.c.consumed_at.is_(None))
                                              .values(consumed_at=now))
                ok = consumed.rowcount == 1  # 0 if a concurrent request used it
            else:
                await conn.execute(update(mysql.web_otp_codes)
                                   .where(mysql.web_otp_codes.c.id == row.id)
                                   .values(attempts=mysql.web_otp_codes.c.attempts + 1))
    if not ok:
        raise invalid
