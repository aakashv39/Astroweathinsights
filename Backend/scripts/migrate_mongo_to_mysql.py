"""
One-off: copy website data from the retired MongoDB into the shared MySQL DB.

- users with a phone_number  -> customers in `users` (matched by contactNo, or
  created exactly like an app sign-up). Users without a phone can't log in with
  OTP, so they are only listed.
- paid transactions          -> `web_orders` (report_status kept as history).
- consultations              -> `web_consultations`.

Safe to re-run: existing orders (same order_id) are skipped.

Usage (needs `pip install pymongo` just for this run):
    cd Backend
    .venv/Scripts/python -m scripts.migrate_mongo_to_mysql "mongodb+srv://..." [--db astrotech_db] [--dry-run]
"""

from __future__ import annotations

import argparse
import asyncio
import re

from sqlalchemy import select

from app.db import mysql
from app.services import users as user_service

PRODUCT_BY_AMOUNT = {999: "bnn_report", 499: "varshphal_report", 2999: "consultation"}


def split_phone(raw: str) -> tuple[str, str] | None:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        return "+91", digits[2:]
    if len(digits) == 10:
        return "+91", digits
    return None


async def main(uri: str, db_name: str, dry_run: bool) -> None:
    from pymongo import MongoClient  # only needed for this script

    mongo = MongoClient(uri)[db_name]
    mysql.init_engine()
    user_map: dict[str, int] = {}  # mongo user id / email -> users.id

    for u in mongo.users.find():
        phone = split_phone(u.get("phone_number"))
        if not phone:
            print(f"SKIP user {u.get('email')}: no usable phone number")
            continue
        if dry_run:
            print(f"would migrate user {u.get('email')} -> {phone[0]} {phone[1]}")
            continue
        try:
            customer = await user_service.get_or_create_customer(*phone)
        except user_service.NotACustomerError:
            print(f"SKIP user {u.get('email')}: number belongs to a partner account")
            continue
        if u.get("email"):
            await user_service.set_email_if_missing(customer.id, u["email"])
        user_map[str(u["_id"])] = customer.id
        if u.get("email"):
            user_map[u["email"]] = customer.id
        print(f"user {u.get('email')} -> users.id {customer.id}")

    for t in mongo.transactions.find({"status": "paid"}):
        uid = user_map.get(str(t.get("user_id"))) or user_map.get(t.get("user_email"))
        if uid is None:
            print(f"SKIP order {t.get('order_id')}: user not migrated")
            continue
        async with mysql.begin() as conn:
            exists = (await conn.execute(select(mysql.web_orders.c.id)
                                         .where(mysql.web_orders.c.order_id == t["order_id"]))).first()
            if exists:
                continue
            if dry_run:
                print(f"would migrate order {t['order_id']}")
                continue
            amount = int(t.get("amount") or 0)
            product = "varshphal_report" if t.get("birth_details") else PRODUCT_BY_AMOUNT.get(amount, "consultation")
            await conn.execute(mysql.web_orders.insert().values(
                order_id=t["order_id"], user_id=uid, product=product, amount=amount,
                currency=t.get("currency", "INR"), status="paid", payment_id=t.get("payment_id"),
                birth_details=t.get("birth_details"), delivery_email=t.get("user_email"),
                # history only: never re-generate old orders on startup
                report_status="emailed" if t.get("report_status") == "ready" else "not_applicable",
                report_path=t.get("report_path"), report_error=t.get("report_error"),
            ))
        print(f"order {t['order_id']} migrated")

    for c in mongo.consultations.find():
        # Consultation user_id was the Mongo user id.
        uid = user_map.get(str(c.get("user_id")))
        if uid is None or dry_run:
            continue
        details = {k: v for k, v in c.items() if k not in ("_id", "user_id", "created_at")}
        async with mysql.begin() as conn:
            await conn.execute(mysql.web_consultations.insert().values(user_id=uid, details=details))

    await mysql.dispose()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mongo_uri")
    ap.add_argument("--db", default="astrotech_db")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    asyncio.run(main(a.mongo_uri, a.db, a.dry_run))
