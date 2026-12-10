"""Razorpay payment gateway: order creation and signature verification."""

import hashlib
import hmac

import razorpay
from fastapi import HTTPException, status

from app.core.config import RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET

client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))


def create_order(amount_inr: int, currency: str = "INR", receipt: str | None = None, notes: dict | None = None):
    data = {
        "amount": int(round(amount_inr * 100)),  # Razorpay expects paise
        "currency": currency,
        "payment_capture": 1,
    }
    if receipt:
        data["receipt"] = receipt[:40]
    if notes:
        data["notes"] = notes
    try:
        return client.order.create(data=data)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


def verify_payment_signature(order_id: str, payment_id: str, signature: str) -> bool:
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature,
        })
        return True
    except razorpay.errors.SignatureVerificationError:
        return False


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    """X-Razorpay-Signature is HMAC-SHA256 of the raw body with the webhook secret."""
    if not RAZORPAY_WEBHOOK_SECRET or not signature:
        return False
    expected = hmac.new(RAZORPAY_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
