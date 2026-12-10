"""
Firebase phone login, tester numbers, provider switch, "My reports" (website + app orders)
and the rule that app orders are left to the Laravel queue.

Run:  cd Backend && .venv/Scripts/python -m pytest tests -q
"""

import time

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwk, jwt

from tests.test_web_flow import (  # noqa: F401  (fixtures)
    BNN_DETAILS, _fetch_all, client, db, login, run, scheduled, sent_otps,
)
from app.db import mysql
from app.services import otp, report_jobs

PROJECT = "astrotech-partner"


def _keypair(kid):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption()).decode()
    pub = key.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    public_jwk = jwk.construct(pub, "RS256").to_dict()
    public_jwk.update(kid=kid, alg="RS256", use="sig")
    return pem, public_jwk


def _token(pem, kid, phone="+919876543210", aud=PROJECT, exp_in=3600):
    now = int(time.time())
    claims = {"iss": f"https://securetoken.google.com/{aud}", "aud": aud, "sub": "uid-1",
              "iat": now, "exp": now + exp_in, "auth_time": now, "phone_number": phone}
    return jwt.encode(claims, pem, algorithm="RS256", headers={"kid": kid})


def _use_keys(monkeypatch, *jwks):
    async def fake_keys(refresh=False):
        return list(jwks)
    monkeypatch.setattr(otp, "_firebase_keys", fake_keys)
    monkeypatch.setattr(otp, "FIREBASE_PROJECT_ID", PROJECT)


def _fb_login(client, token, number="9876543210"):
    return client.post("/auth/firebase/verify",
                       json={"countryCode": "+91", "contactNo": number, "idToken": token})


# ── Firebase ──────────────────────────────────────────────────────────────────

def test_firebase_token_logs_into_the_same_customer(client, sent_otps, monkeypatch):
    pem, pub = _keypair("k1")
    _use_keys(monkeypatch, pub)
    first = login(client, sent_otps)  # existing customer via MSG91 flow
    resp = _fb_login(client, _token(pem, "k1"))
    assert resp.status_code == 200, resp.text
    assert resp.json()["user"]["id"] == first["user"]["id"]
    assert len(run(_fetch_all(mysql.users))) == 1


def test_firebase_rejects_other_number_project_key_or_expired(client, monkeypatch):
    pem, pub = _keypair("k1")
    other_pem, _ = _keypair("k1")  # same kid, different key = forged signature
    _use_keys(monkeypatch, pub)
    bad = [
        _token(pem, "k1", phone="+919999999999"),      # proves another number
        _token(pem, "k1", aud="someone-else"),          # another Firebase project
        _token(other_pem, "k1"),                        # wrong signature
        _token(pem, "unknown-kid"),                     # unknown key
        _token(pem, "k1", exp_in=-600),                 # expired
    ]
    for token in bad:
        assert _fb_login(client, token).status_code == 400
    assert run(_fetch_all(mysql.users)) == []


# ── Tester numbers & provider ─────────────────────────────────────────────────

def test_tester_number_uses_fixed_code_without_sms(client, sent_otps, monkeypatch):
    monkeypatch.setattr(otp, "OTP_TEST_NUMBERS", {"9000000001"})
    monkeypatch.setattr(otp, "OTP_TEST_CODE", "424242")
    body = {"countryCode": "+91", "contactNo": "9000000001"}
    assert client.post("/auth/otp/check", json=body).json() == {"testNumber": True}
    assert client.post("/auth/otp/send", json=body).status_code == 200
    assert sent_otps == {}  # no SMS
    assert client.post("/auth/otp/verify", json={**body, "otp": "111111"}).status_code == 400
    assert client.post("/auth/otp/verify", json={**body, "otp": "424242"}).status_code == 200
    assert client.post("/auth/otp/check", json={**body, "contactNo": "9876543210"}).json() == {"testNumber": False}


def test_provider_follows_admin_setting(client, monkeypatch):
    monkeypatch.setattr(otp, "OTP_PROVIDER", "msg91")
    assert client.get("/auth/otp/config").json() == {"provider": "msg91"}

    async def set_flag(value):
        async with mysql.begin() as conn:
            await conn.execute(mysql.systemflag.delete())
            await conn.execute(mysql.systemflag.insert().values(name="otpProvider", value=value))
    run(set_flag("firebase"))
    assert client.get("/auth/otp/config").json() == {"provider": "firebase"}
    run(set_flag("msg91"))
    assert client.get("/auth/otp/config").json() == {"provider": "msg91"}


# ── My reports ────────────────────────────────────────────────────────────────

async def _seed_orders(user_id, other_id, pdf):
    rows = [
        dict(order_id="order_web1", user_id=user_id, status="paid", report_status="emailed", report_path=str(pdf)),
        dict(order_id="app_123", user_id=user_id, status="paid", report_status="pending", report_path=None),
        dict(order_id="order_unpaid", user_id=user_id, status="created", report_status="pending", report_path=None),
        dict(order_id="order_other", user_id=other_id, status="paid", report_status="emailed", report_path=str(pdf)),
    ]
    async with mysql.begin() as conn:
        for r in rows:
            await conn.execute(mysql.web_orders.insert().values(
                product="bnn_report", amount=999, currency="INR", birth_details=BNN_DETAILS,
                delivery_email="a@example.com", **r))


def test_my_reports_lists_website_and_app_orders(client, sent_otps, tmp_path):
    session = login(client, sent_otps)
    pdf = tmp_path / "r.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    run(_seed_orders(session["user"]["id"], session["user"]["id"] + 99, pdf))

    auth = {"Authorization": f"Bearer {session['access_token']}"}
    items = client.get("/my-reports", headers=auth).json()
    by_id = {i["order_id"]: i for i in items}
    assert set(by_id) == {"order_web1", "app_123"}  # unpaid and other users' orders hidden
    assert by_id["order_web1"]["source"] == "website" and by_id["order_web1"]["downloadable"]
    assert by_id["app_123"]["source"] == "app" and not by_id["app_123"]["downloadable"]
    assert by_id["app_123"]["client_name"] == "Test User"
    assert client.get("/report/order_web1/download", headers=auth).status_code == 200
    assert client.get("/report/order_other/download", headers=auth).status_code == 404
    assert client.get("/my-reports").status_code == 401


def test_website_jobs_never_touch_app_orders(db, monkeypatch):
    async def seed():
        async with mysql.begin() as conn:
            for oid, st in (("app_1", "pending"), ("app_2", "generating"), ("order_1", "generating")):
                await conn.execute(mysql.web_orders.insert().values(
                    order_id=oid, user_id=1, product="bnn_report", amount=999, currency="INR",
                    status="paid", birth_details=BNN_DETAILS, report_status=st))
    run(seed())
    started = []
    monkeypatch.setattr(report_jobs, "schedule", started.append)
    run(report_jobs.resume_unfinished())
    assert started == ["order_1"]

    run(report_jobs.generate_and_deliver("app_1"))  # direct call is a no-op too
    status = {r["order_id"]: r["report_status"] for r in run(_fetch_all(mysql.web_orders))}
    assert status == {"app_1": "pending", "app_2": "generating", "order_1": "pending"}


# ── Continue with Google ──────────────────────────────────────────────────────

def _google_token(pem, kid, email="Asha@Gmail.com", verified=True, name="Asha"):
    now = int(time.time())
    claims = {"iss": f"https://securetoken.google.com/{PROJECT}", "aud": PROJECT, "sub": "uid-g",
              "iat": now, "exp": now + 3600, "auth_time": now, "email": email,
              "email_verified": verified, "name": name,
              "firebase": {"sign_in_provider": "google.com"}}
    return jwt.encode(claims, pem, algorithm="RS256", headers={"kid": kid})


def test_google_login_creates_then_reuses_the_customer_by_email(client, monkeypatch):
    pem, pub = _keypair("g1")
    _use_keys(monkeypatch, pub)
    first = client.post("/auth/google/verify", json={"idToken": _google_token(pem, "g1")})
    assert first.status_code == 200, first.text
    user = first.json()["user"]
    assert user["email"] == "asha@gmail.com" and user["name"] == "Asha" and user["contactNo"] is None
    roles = run(_fetch_all(mysql.user_roles))
    assert [(r["userId"], r["roleId"]) for r in roles] == [(user["id"], mysql.CUSTOMER_ROLE_ID)]

    again = client.post("/auth/google/verify", json={"idToken": _google_token(pem, "g1", email="asha@gmail.com")})
    assert again.json()["user"]["id"] == user["id"]
    assert len(run(_fetch_all(mysql.users))) == 1
    me = client.get("/users/me", headers={"Authorization": f"Bearer {again.json()['access_token']}"})
    assert me.json()["email"] == "asha@gmail.com"


def test_google_login_needs_a_verified_email(client, monkeypatch):
    pem, pub = _keypair("g1")
    _use_keys(monkeypatch, pub)
    for token in (_google_token(pem, "g1", verified=False), _google_token(pem, "g1", email="")):
        assert client.post("/auth/google/verify", json={"idToken": token}).status_code == 400
    assert run(_fetch_all(mysql.users)) == []
