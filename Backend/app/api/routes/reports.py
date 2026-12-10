"""Status and download of paid reports. Reports are only produced for paid orders
(see services/report_jobs.py); there is no free generation endpoint."""

import json
import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app import schemas
from app.core import security
from app.services import orders

router = APIRouter(tags=["Reports"])


async def _own_order(order_id: str, user: schemas.User) -> dict:
    order = await orders.get(order_id)
    if not order or order["user_id"] != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


REPORT_TITLES = {
    "bnn_report": "Bhrigu Nandi Nadi Report",
    "varshphal_report": "Varshphal Report",
}


def _details(raw) -> dict:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return {}
    return raw if isinstance(raw, dict) else {}


@router.get("/my-reports", response_model=list[schemas.MyReport])
async def my_reports(current_user: schemas.User = Depends(security.get_current_user)):
    """Reports bought on the website or in the app (same account, same table)."""
    out = []
    for o in await orders.list_reports(current_user.id):
        out.append({
            "order_id": o["order_id"],
            "product": o["product"],
            "title": REPORT_TITLES.get(o["product"], "Report"),
            "source": "app" if o["order_id"].startswith("app_") else "website",
            "client_name": _details(o["birth_details"]).get("client_name"),
            "created_at": o["created_at"].isoformat(),  # date shown only (app rows use Laravel time)
            "report_status": o["report_status"],
            "downloadable": o["report_status"] in ("ready", "emailed")
            and bool(o["report_path"]) and os.path.exists(o["report_path"]),
        })
    return out


@router.get("/report-status/{order_id}", response_model=schemas.ReportStatusResponse)
async def report_status(order_id: str, current_user: schemas.User = Depends(security.get_current_user)):
    order = await _own_order(order_id, current_user)
    return {
        "order_id": order_id,
        "product": order["product"],
        "payment_status": order["status"],
        "report_status": order["report_status"],
        "delivery_email": order["delivery_email"],
        # Internal error details stay in the DB; the customer gets a generic hint.
        "error": "We could not deliver your report automatically. Our team has been notified."
        if order["report_status"] == "failed" else None,
    }


@router.get("/report/{order_id}/download")
async def download_report(order_id: str, current_user: schemas.User = Depends(security.get_current_user)):
    """Fallback for customers who did not get the email."""
    order = await _own_order(order_id, current_user)
    if order["status"] != "paid":
        raise HTTPException(status_code=403, detail="Payment not verified for this order")
    pdf_path = order["report_path"]
    if not pdf_path or not os.path.exists(pdf_path):
        raise HTTPException(status_code=409, detail=f"Report not ready (status: {order['report_status']})")
    return FileResponse(path=pdf_path, filename=os.path.basename(pdf_path), media_type="application/pdf")
