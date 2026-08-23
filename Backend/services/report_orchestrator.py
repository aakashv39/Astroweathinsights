"""
Orchestrates automatic report generation after a payment is verified.
"""

import os
import asyncio
import traceback

import database
from core.report.report_service import run_report_pipeline

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "generated_reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


async def generate_and_store_report(order_id: str) -> None:
    txn = await database.transaction_collection.find_one({"order_id": order_id})
    if not txn or not txn.get("birth_details"):
        return

    try:
        await database.transaction_collection.update_one(
            {"order_id": order_id}, {"$set": {"report_status": "generating"}}
        )

        bd = txn["birth_details"]
        output_path = os.path.join(REPORTS_DIR, f"{order_id}.pdf")

        # run_report_pipeline is synchronous/CPU-bound (swisseph + reportlab);
        # offload to a thread so it doesn't block the event loop.
        pdf_path = await asyncio.to_thread(
            run_report_pipeline,
            birth_date=bd["birth_date"],
            birth_time=bd["birth_time"],
            lat=bd["lat"],
            lon=bd["lon"],
            timezone=bd["timezone"],
            target_year=bd["target_year"],
            client_name=bd["client_name"],
            output_path=output_path,
        )

        await database.transaction_collection.update_one(
            {"order_id": order_id},
            {"$set": {"report_status": "ready", "report_path": pdf_path}},
        )

        await deliver_report(txn)
    except Exception as exc:
        traceback.print_exc()
        await database.transaction_collection.update_one(
            {"order_id": order_id},
            {"$set": {"report_status": "failed", "report_error": str(exc)}},
        )


async def deliver_report(transaction: dict) -> None:
    """
    Interim delivery: the report is generated and marked 'ready'; the user
    retrieves it via GET /report/{order_id}/download (auth-gated). No email
    is sent yet — delivery method is still to be decided. To add email later,
    implement this function to send transaction['user_email'] + the stored
    report_path via a provider; nothing else in the pipeline needs to change.
    """
    return None
