"""
Website flow against an SQLite stand-in for the shared MySQL database:
phone-OTP login, server-side pricing, paid-once report scheduling, and
report generation + email delivery.

Run:  cd Backend && .venv/Scripts/python -m pytest tests -q
"""

import asyncio
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("RAZORPAY_KEY_ID", "rzp_test_x")
os.environ.setdefault("RAZORPAY_KEY_SECRET", "rzp_test_y")

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.db import mysql  # noqa: E402
from app.services import mailer, orders, otp, payments, report_jobs  # noqa: E402

BNN_DETAILS = {
    "client_name": "Test User", "year": 1986, "month": 11, "day": 16, "hour": 10, "minute": 45,
    "timezone_offset": 5.5, "latitude": 32.7266, "longitude": 74.857, "place_name": "Jammu",
}


def run(coro):
    return asyncio.run(coro)


async def _fetch_all(table, *where):
    async with mysql.begin() as conn:
        return [dict(r._mapping) for r in (await conn.execute(select(table).where(*where))).all()]


@pytest.fixture()
def db(tmp_path):
    url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"

    async def setup():
        engine = mysql.init_engine(url)
        async with engine.begin() as conn:
            await conn.run_sync(mysql.metadata.create_all)
        await engine.dispose()

    run(setup())
    # NullPool: each test helper and the TestClient run their own event loop.
    mysql.init_engine(url, poolclass=NullPool)
    yield
    run(mysql.dispose())


@pytest.fixture()
def sent_otps(monkeypatch):
    sent = {}

    async def fake_deliver(phone, code):
        sent[phone] = code

    monkeypatch.setattr(otp, "_deliver", fake_deliver)
    return sent


@pytest.fixture()
def scheduled(monkeypatch):
    calls = []
    monkeypatch.setattr(report_jobs, "schedule", lambda order_id: calls.append(order_id))
    monkeypatch.setattr(report_jobs, "resume_unfinished", lambda: asyncio.sleep(0))
    return calls


@pytest.fixture()
def client(db, sent_otps, scheduled):
    from app.main import app
    with TestClient(app) as c:
        yield c


def login(client, sent_otps, number="9876543210"):
    assert client.post("/auth/otp/send", json={"countryCode": "+91", "contactNo": number}).status_code == 200
    resp = client.post("/auth/otp/verify",
                       json={"countryCode": "+91", "contactNo": number, "otp": sent_otps["91" + number]})
    assert resp.status_code == 200, resp.text
    return resp.json()


# ── Auth ──────────────────────────────────────────────────────────────────────

def test_otp_login_creates_app_compatible_customer_once(client, sent_otps):
    first = login(client, sent_otps)
    user_id = first["user"]["id"]

    users = run(_fetch_all(mysql.users))
    assert len(users) == 1
    assert users[0]["contactNo"] == "9876543210" and users[0]["countryCode"] == "+91"
    assert users[0]["referral_token"] == "REF" + "".join(chr(65 + int(d)) for d in str(user_id))
    assert users[0]["password"].startswith("$2")  # bcrypt, as Laravel expects
    roles = run(_fetch_all(mysql.user_roles))
    assert [(r["userId"], r["roleId"]) for r in roles] == [(user_id, 3)]
    assert len(run(_fetch_all(mysql.user_device_details))) == 1

    # Same number again (after the resend cooldown) -> same account, no duplicates.
    run(_age_otps())
    second = login(client, sent_otps)
    assert second["user"]["id"] == user_id
    assert len(run(_fetch_all(mysql.users))) == 1

    me = client.get("/users/me", headers={"Authorization": f"Bearer {second['access_token']}"})
    assert me.status_code == 200 and me.json()["contactNo"] == "9876543210"


async def _age_otps():
    from datetime import timedelta
    from sqlalchemy import update
    async with mysql.begin() as conn:
        await conn.execute(update(mysql.web_otp_codes).values(
            created_at=mysql.utcnow() - timedelta(minutes=2)))


def test_wrong_otp_counts_attempts_and_code_is_single_use(client, sent_otps):
    client.post("/auth/otp/send", json={"countryCode": "+91", "contactNo": "9000000001"})
    good = sent_otps["919000000001"]
    bad = "000000" if good != "000000" else "111111"

    resp = client.post("/auth/otp/verify", json={"countryCode": "+91", "contactNo": "9000000001", "otp": bad})
    assert resp.status_code == 400
    assert run(_fetch_all(mysql.web_otp_codes))[0]["attempts"] == 1  # survived the error

    ok = client.post("/auth/otp/verify", json={"countryCode": "+91", "contactNo": "9000000001", "otp": good})
    assert ok.status_code == 200
    again = client.post("/auth/otp/verify", json={"countryCode": "+91", "contactNo": "9000000001", "otp": good})
    assert again.status_code == 400


def test_partner_number_cannot_log_in_as_customer(client, sent_otps):
    async def add_partner():
        async with mysql.begin() as conn:
            res = await conn.execute(mysql.users.insert().values(contactNo="9898989898", countryCode="+91"))
            await conn.execute(mysql.user_roles.insert().values(userId=res.inserted_primary_key[0], roleId=2))
    run(add_partner())

    client.post("/auth/otp/send", json={"countryCode": "+91", "contactNo": "9898989898"})
    resp = client.post("/auth/otp/verify", json={"countryCode": "+91", "contactNo": "9898989898",
                                                 "otp": sent_otps["919898989898"]})
    assert resp.status_code == 403


# ── Orders ────────────────────────────────────────────────────────────────────

@pytest.fixture()
def razorpay_stub(monkeypatch):
    created = []

    def fake_create_order(amount_inr, currency="INR", receipt=None, notes=None):
        order = {"id": f"order_{len(created) + 1}", "amount": amount_inr * 100, "currency": currency}
        created.append(amount_inr)
        return order

    monkeypatch.setattr(payments, "create_order", fake_create_order)
    monkeypatch.setattr(payments, "verify_payment_signature", lambda *a: True)
    monkeypatch.setattr(payments, "RAZORPAY_WEBHOOK_SECRET", "whsec")
    return created


def _bnn_order(client, token, **extra):
    body = {"product": "bnn_report", "birth_details": BNN_DETAILS, "delivery_email": "buyer@example.com"}
    body.update(extra)
    return client.post("/create-order", json=body, headers={"Authorization": f"Bearer {token}"})


def test_price_is_set_by_server_not_client(client, sent_otps, razorpay_stub):
    token = login(client, sent_otps)["access_token"]
    resp = _bnn_order(client, token, amount=1)
    assert resp.status_code == 200, resp.text
    assert razorpay_stub == [999]
    row = run(_fetch_all(mysql.web_orders))[0]
    assert float(row["amount"]) == 999 and row["report_status"] == "pending"
    assert row["delivery_email"] == "buyer@example.com"
    # The delivery email is remembered on the account that had none.
    assert run(_fetch_all(mysql.users))[0]["email"] == "buyer@example.com"


def test_report_order_requires_valid_details_and_email(client, sent_otps, razorpay_stub):
    token = login(client, sent_otps)["access_token"]
    assert _bnn_order(client, token, birth_details={"year": 1986}).status_code == 422
    assert _bnn_order(client, token, delivery_email=None).status_code == 422
    assert razorpay_stub == []


def _webhook(client, order_id, payment_id="pay_1"):
    body = json.dumps({"event": "payment.captured", "payload": {
        "payment": {"entity": {"id": payment_id, "order_id": order_id}}}}).encode()
    sig = hmac.new(b"whsec", body, hashlib.sha256).hexdigest()
    return client.post("/razorpay/webhook", content=body,
                       headers={"X-Razorpay-Signature": sig, "Content-Type": "application/json"})


def test_verify_and_webhook_start_the_report_exactly_once(client, sent_otps, razorpay_stub, scheduled):
    token = login(client, sent_otps)["access_token"]
    order_id = _bnn_order(client, token).json()["id"]

    assert _webhook(client, order_id).status_code == 200
    verify = client.post("/verify-payment", json={"razorpay_order_id": order_id,
                                                  "razorpay_payment_id": "pay_1", "razorpay_signature": "sig"})
    assert verify.status_code == 200 and verify.json()["delivery_email"] == "buyer@example.com"
    assert _webhook(client, order_id).status_code == 200
    assert scheduled == [order_id]
    assert run(_fetch_all(mysql.web_orders))[0]["status"] == "paid"


def test_webhook_rejects_bad_signature(client, razorpay_stub):
    resp = client.post("/razorpay/webhook", content=b"{}", headers={"X-Razorpay-Signature": "nope"})
    assert resp.status_code == 400


# ── Report job ────────────────────────────────────────────────────────────────

def test_paid_order_is_generated_and_emailed_once(db, tmp_path, monkeypatch):
    async def seed():
        async with mysql.begin() as conn:
            await conn.execute(mysql.web_orders.insert().values(
                order_id="order_x", user_id=1, product="bnn_report", amount=999, currency="INR",
                status="paid", birth_details=BNN_DETAILS, delivery_email="buyer@example.com",
                report_status="pending"))
    run(seed())

    pdf = tmp_path / "order_x.pdf"

    def fake_build(order):
        pdf.write_bytes(b"%PDF-1.4 test")
        return pdf

    emails = []

    async def fake_send(**kwargs):
        emails.append(kwargs)

    monkeypatch.setattr(report_jobs, "_build_pdf", fake_build)
    monkeypatch.setattr(mailer, "send_email", fake_send)

    run(report_jobs.generate_and_deliver("order_x"))
    run(report_jobs.generate_and_deliver("order_x"))  # duplicate trigger is a no-op

    assert len(emails) == 1
    assert emails[0]["to"] == "buyer@example.com" and emails[0]["attachment"] == pdf
    row = run(orders.get("order_x"))
    assert row["report_status"] == "emailed" and row["report_path"] == str(pdf)


def test_email_failure_marks_order_failed(db, tmp_path, monkeypatch):
    async def seed():
        async with mysql.begin() as conn:
            await conn.execute(mysql.web_orders.insert().values(
                order_id="order_y", user_id=1, product="bnn_report", amount=999, currency="INR",
                status="paid", birth_details=BNN_DETAILS, delivery_email="buyer@example.com",
                report_status="pending"))
    run(seed())
    pdf = tmp_path / "order_y.pdf"
    pdf.write_bytes(b"%PDF")

    async def boom(**kwargs):
        raise RuntimeError("smtp down")

    async def no_sleep(_):
        return None

    monkeypatch.setattr(report_jobs, "_build_pdf", lambda order: pdf)
    monkeypatch.setattr(mailer, "send_email", boom)
    monkeypatch.setattr(report_jobs.asyncio, "sleep", no_sleep)

    run(report_jobs.generate_and_deliver("order_y"))
    row = run(orders.get("order_y"))
    assert row["report_status"] == "failed" and "smtp down" in row["report_error"]
