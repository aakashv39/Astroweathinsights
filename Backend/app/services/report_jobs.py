"""
Background report jobs: after a payment is confirmed, build the report PDF and
email it to the customer, recording progress on the `web_orders` row.

This is platform glue (DB + engines + email); the engines themselves
(tajik_varshphal, Brighu-Nandi-Nadi) stay free of database code.

report_status: pending -> generating -> ready -> emailed   (or failed)
"""

from __future__ import annotations

import asyncio
import html as html_lib
import logging
import os
import traceback
from pathlib import Path

from sqlalchemy import select, update

from app.core.config import REPORTS_DIR
from app.db import mysql
from app.services import mailer
from app.services.bnn_engine import generate_bnn_report

log = logging.getLogger(__name__)

os.makedirs(REPORTS_DIR, exist_ok=True)

# Report generation is CPU-bound; don't run too many at once.
_generation_slots = asyncio.Semaphore(2)
# Keep references to fire-and-forget tasks so they aren't garbage-collected.
_running: set[asyncio.Task] = set()

REPORT_NAMES = {
    "bnn_report": "Bhrigu Nandi Nadi Report",
    "varshphal_report": "Varshphal Report",
}


async def _set(order_id: str, **values) -> None:
    async with mysql.begin() as conn:
        await conn.execute(update(mysql.web_orders)
                           .where(mysql.web_orders.c.order_id == order_id)
                           .values(updated_at=mysql.utcnow(), **values))


def _build_pdf(order: dict) -> Path:
    output_path = Path(REPORTS_DIR) / f"{order['order_id']}.pdf"
    bd = order["birth_details"]
    if order["product"] == "bnn_report":
        return generate_bnn_report(bd, output_path)
    if order["product"] == "varshphal_report":
        from tajik_varshphal.core.report.report_service import run_report_pipeline
        return Path(run_report_pipeline(
            birth_date=bd["birth_date"], birth_time=bd["birth_time"],
            lat=bd["lat"], lon=bd["lon"], timezone=bd["timezone"],
            target_year=bd["target_year"], client_name=bd["client_name"],
            output_path=str(output_path),
        ))
    raise ValueError(f"No report engine for product {order['product']!r}")


# App orders (order_id "app_...") share web_orders but are built by the Laravel queue
# (GenerateReportJob, wallet refund on failure). This service never touches them.
_APP_ORDER = mysql.web_orders.c.order_id.startswith("app_", autoescape=True)


async def generate_and_deliver(order_id: str) -> None:
    """Generate the PDF for a paid order and email it. Safe to call more than
    once: only the call that moves the order from 'pending' does the work."""
    if order_id.startswith("app_"):
        return
    async with mysql.begin() as conn:
        claimed = await conn.execute(
            update(mysql.web_orders)
            .where(mysql.web_orders.c.order_id == order_id,
                   mysql.web_orders.c.status == "paid",
                   mysql.web_orders.c.report_status == "pending")
            .values(report_status="generating", report_error=None, updated_at=mysql.utcnow()))
        if claimed.rowcount != 1:
            return
        order = dict((await conn.execute(
            select(mysql.web_orders).where(mysql.web_orders.c.order_id == order_id))).first()._mapping)

    try:
        async with _generation_slots:
            pdf_path = await asyncio.to_thread(_build_pdf, order)
        await _set(order_id, report_status="ready", report_path=str(pdf_path))
    except Exception as exc:
        traceback.print_exc()
        await _set(order_id, report_status="failed", report_error=f"generation: {exc}")
        return

    await deliver_report(order, Path(pdf_path))


async def deliver_report(order: dict, pdf_path: Path) -> None:
    """Email the finished PDF to the order's delivery address (one retry)."""
    name = REPORT_NAMES.get(order["product"], "Report")
    client = (order.get("birth_details") or {}).get("client_name") or "there"
    text = (
        f"Dear {client},\n\n"
        f"Thank you for your purchase. Your {name} is attached to this email as a PDF.\n\n"
        f"Order reference: {order['order_id']}\n\n"
        "If you have any questions, just reply to this email.\n\n"
        "Warm regards,\nAstroTech Wealth"
    )
    safe_client = html_lib.escape(client)
    html = (
        f"<p>Dear {safe_client},</p>"
        f"<p>Thank you for your purchase. Your <strong>{name}</strong> is attached to this email as a PDF.</p>"
        f"<p style=\"color:#64748b\">Order reference: {order['order_id']}</p>"
        "<p>If you have any questions, just reply to this email.</p>"
        "<p>Warm regards,<br>AstroTech Wealth</p>"
    )
    last_error = None
    for attempt in range(2):
        try:
            await mailer.send_email(
                to=order["delivery_email"],
                subject=f"Your {name} from AstroTech Wealth",
                text=text, html=html,
                attachment=pdf_path,
                attachment_name=f"{name.replace(' ', '_')}.pdf",
            )
            await _set(order["order_id"], report_status="emailed")
            return
        except Exception as exc:
            last_error = exc
            log.warning("Email for order %s failed (attempt %d): %s", order["order_id"], attempt + 1, exc)
            if attempt == 0:
                await asyncio.sleep(5)
    await _set(order["order_id"], report_status="failed", report_error=f"email: {last_error}")


def schedule(order_id: str) -> None:
    """Start report work in the background without tying it to a request."""
    task = asyncio.create_task(generate_and_deliver(order_id))
    _running.add(task)
    task.add_done_callback(_running.discard)


async def resume_unfinished() -> None:
    """On startup: re-queue paid orders whose report never finished (e.g. the
    server restarted mid-job). Assumes a single backend process."""
    async with mysql.begin() as conn:
        await conn.execute(update(mysql.web_orders)
                           .where(mysql.web_orders.c.status == "paid",
                                  mysql.web_orders.c.report_status == "generating",
                                  ~_APP_ORDER)
                           .values(report_status="pending"))
        pending = (await conn.execute(
            select(mysql.web_orders.c.order_id)
            .where(mysql.web_orders.c.status == "paid",
                   mysql.web_orders.c.report_status == "pending",
                   ~_APP_ORDER))).scalars().all()
    for order_id in pending:
        schedule(order_id)
    if pending:
        log.info("Re-queued %d unfinished report order(s)", len(pending))
