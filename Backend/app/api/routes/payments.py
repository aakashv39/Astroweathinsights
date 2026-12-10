import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app import schemas
from app.core import security
from app.services import orders, payments, report_jobs

log = logging.getLogger(__name__)

router = APIRouter(tags=["Payments"])


@router.post("/create-order")
async def create_payment_order(order: schemas.OrderCreate,
                               current_user: schemas.User = Depends(security.get_current_user)):
    return await orders.create(order, current_user)


async def _on_paid(order_id: str, payment_id: str | None) -> None:
    """Shared by verify and webhook: only the first confirmation starts the report."""
    if await orders.mark_paid(order_id, payment_id):
        if orders.needs_report(await orders.get(order_id)):
            report_jobs.schedule(order_id)


@router.post("/verify-payment")
async def verify_payment(data: schemas.PaymentVerify):
    if not payments.verify_payment_signature(data.razorpay_order_id, data.razorpay_payment_id, data.razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid payment signature")

    order = await orders.get(data.razorpay_order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    await _on_paid(data.razorpay_order_id, data.razorpay_payment_id)
    return {
        "status": "success",
        "message": "Payment verified successfully",
        "order_id": data.razorpay_order_id,
        "product": order["product"],
        "delivery_email": order["delivery_email"],
    }


@router.post("/razorpay/webhook")
async def razorpay_webhook(request: Request):
    """Server-to-server confirmation from Razorpay (events: payment.captured, order.paid).

    Makes delivery independent of the browser: if the customer closes the tab
    right after paying, the report is still generated and emailed.
    """
    body = await request.body()
    if not payments.verify_webhook_signature(body, request.headers.get("X-Razorpay-Signature", "")):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    event = json.loads(body)
    payload = event.get("payload", {})
    payment = (payload.get("payment") or {}).get("entity") or {}
    order_id = ((payload.get("order") or {}).get("entity") or {}).get("id") or payment.get("order_id")

    if event.get("event") in ("payment.captured", "order.paid") and order_id:
        if await orders.get(order_id):  # ignore orders that aren't the website's (e.g. app wallet)
            await _on_paid(order_id, payment.get("id"))
        else:
            log.info("Webhook for unknown order %s ignored", order_id)
    return {"status": "ok"}
