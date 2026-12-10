"""
Website orders (`web_orders`): creation with a server-side price, and an
idempotent "mark paid" used by both /verify-payment and the Razorpay webhook.
"""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, update

from app import schemas
from app.core.config import PRODUCT_PRICES
from app.db import mysql
from app.services import payments
from app.services import users as user_service

# Products that produce a PDF report, and the schema their birth details must match.
REPORT_PRODUCTS = {
    "bnn_report": schemas.BnnBirthDetails,
    "varshphal_report": schemas.ReportRequest,
}


def _validate_details(product: str, raw: Optional[dict]) -> Optional[dict]:
    model = REPORT_PRODUCTS.get(product)
    if model is None:
        return None
    if not raw:
        raise HTTPException(status_code=422, detail="Birth details are required for this report.")
    try:
        return model(**raw).model_dump()
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors(include_url=False, include_context=False))


async def create(order: schemas.OrderCreate, user: schemas.User) -> dict:
    """Create the Razorpay order and the matching `web_orders` row; returns the Razorpay order."""
    amount = PRODUCT_PRICES[order.product]
    details = _validate_details(order.product, order.birth_details)
    is_report = order.product in REPORT_PRODUCTS

    email = order.delivery_email or user.email
    if is_report and not email:
        raise HTTPException(status_code=422, detail="An email address is required to deliver the report.")

    rp_order = payments.create_order(amount, "INR", receipt=f"web-{user.id}-{order.product}",
                                     notes={"product": order.product, "user_id": str(user.id)})

    async with mysql.begin() as conn:
        await conn.execute(mysql.web_orders.insert().values(
            order_id=rp_order["id"],
            user_id=user.id,
            product=order.product,
            amount=amount,
            currency="INR",
            status="created",
            birth_details=details,
            delivery_email=email if is_report else None,
            report_status="pending" if is_report else "not_applicable",
        ))

    if order.delivery_email:
        await user_service.set_email_if_missing(user.id, order.delivery_email)
    return rp_order


async def mark_paid(order_id: str, payment_id: Optional[str]) -> bool:
    """Mark an order paid. Returns True only for the call that changed it,
    so the report job is started exactly once (verify and webhook may race)."""
    async with mysql.begin() as conn:
        result = await conn.execute(
            update(mysql.web_orders)
            .where(mysql.web_orders.c.order_id == order_id, mysql.web_orders.c.status == "created")
            .values(status="paid", payment_id=payment_id, updated_at=mysql.utcnow())
        )
        return result.rowcount == 1


async def get(order_id: str) -> Optional[dict]:
    async with mysql.begin() as conn:
        row = (await conn.execute(
            select(mysql.web_orders).where(mysql.web_orders.c.order_id == order_id)
        )).first()
    return dict(row._mapping) if row else None


def needs_report(order: Optional[dict]) -> bool:
    return bool(order) and order["product"] in REPORT_PRODUCTS


async def list_reports(user_id: int) -> list[dict]:
    """The user's paid report orders, newest first. App orders (order_id "app_...", paid
    from the app wallet) live in the same table, so both channels show up."""
    async with mysql.begin() as conn:
        rows = (await conn.execute(
            select(mysql.web_orders)
            .where(mysql.web_orders.c.user_id == user_id,
                   mysql.web_orders.c.status == "paid",
                   mysql.web_orders.c.product.in_(tuple(REPORT_PRODUCTS)))
            .order_by(mysql.web_orders.c.created_at.desc())
            .limit(100)
        )).all()
    return [dict(r._mapping) for r in rows]
