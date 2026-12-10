"""
Customers in the shared `users` table (owned by the Laravel mobile backend).

A customer created here must look exactly like one the app creates
(UserController::addAppUser), so the same phone number logs in to both:
a `users` row, a `user_roles` row with roleId 3 and a `user_device_details` row.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import and_, func, select, update

from app import schemas
from app.db import mysql

# Laravel's app login stores this password for OTP users (loginAppUser).
LARAVEL_DUMMY_PASSWORD = "dummy@123"

_USER_COLUMNS = (
    mysql.users.c.id, mysql.users.c.name, mysql.users.c.email,
    mysql.users.c.contactNo, mysql.users.c.countryCode,
)


def number_to_character_string(number: int) -> str:
    """Port of Laravel's numberToCharacterString: each digit d -> chr(ord('A') + d)."""
    return "".join(chr(ord("A") + int(d)) for d in str(number))


def _active():
    return and_(mysql.users.c.isDelete == False, mysql.users.c.deleted_at.is_(None))  # noqa: E712


def _to_schema(row) -> schemas.User:
    m = row._mapping
    return schemas.User(
        id=m["id"], name=m["name"] or None, email=m["email"] or None,
        contactNo=m["contactNo"], countryCode=m["countryCode"] or "+91",
    )


async def get_user(user_id: int) -> Optional[schemas.User]:
    async with mysql.begin() as conn:
        row = (await conn.execute(
            select(*_USER_COLUMNS).where(mysql.users.c.id == user_id, _active())
        )).first()
    return _to_schema(row) if row else None


class NotACustomerError(Exception):
    """The number belongs to a non-customer account (e.g. astrologer/admin)."""


async def get_or_create_customer(country_code: str, contact_no: str) -> schemas.User:
    from app.core.security import hash_password  # avoid import cycle

    async with mysql.begin() as conn:
        rows = (await conn.execute(
            select(*_USER_COLUMNS, mysql.user_roles.c.roleId)
            .select_from(mysql.users.outerjoin(
                mysql.user_roles, mysql.user_roles.c.userId == mysql.users.c.id))
            .where(mysql.users.c.contactNo == contact_no, _active())
        )).all()

        customer = next((r for r in rows if r._mapping["roleId"] == mysql.CUSTOMER_ROLE_ID), None)
        if customer:
            return _to_schema(customer)
        if rows:
            raise NotACustomerError()

        now = mysql.utcnow()
        result = await conn.execute(mysql.users.insert().values(
            name="",
            contactNo=contact_no,
            email="",
            password=hash_password(LARAVEL_DUMMY_PASSWORD),
            countryCode=country_code,
            country="india" if country_code == "+91" else None,
            referral_token="",
            referrer_id=0,
            isActive=True,
            isDelete=False,
            created_at=now,
            updated_at=now,
        ))
        user_id = result.inserted_primary_key[0]
        await conn.execute(update(mysql.users).where(mysql.users.c.id == user_id).values(
            referral_token="REF" + number_to_character_string(user_id)))
        await conn.execute(mysql.user_roles.insert().values(
            userId=user_id, roleId=mysql.CUSTOMER_ROLE_ID, created_at=now, updated_at=now))
        await conn.execute(mysql.user_device_details.insert().values(
            userId=user_id, appId="1", created_at=now, updated_at=now))

        row = (await conn.execute(select(*_USER_COLUMNS).where(mysql.users.c.id == user_id))).first()
        return _to_schema(row)


async def get_or_create_customer_by_email(email: str, name: str = "") -> schemas.User:
    """Google login: the customer with this email, or a new one like the app creates
    for "Continue with Google" (UserController::addAppUser: email set, no phone)."""
    from app.core.security import hash_password  # avoid import cycle

    async with mysql.begin() as conn:
        rows = (await conn.execute(
            select(*_USER_COLUMNS, mysql.user_roles.c.roleId)
            .select_from(mysql.users.outerjoin(
                mysql.user_roles, mysql.user_roles.c.userId == mysql.users.c.id))
            .where(func.lower(mysql.users.c.email) == email, _active())
        )).all()

        customer = next((r for r in rows if r._mapping["roleId"] == mysql.CUSTOMER_ROLE_ID), None)
        if customer:
            return _to_schema(customer)
        if rows:
            raise NotACustomerError()

        now = mysql.utcnow()
        result = await conn.execute(mysql.users.insert().values(
            name=name or "",
            contactNo=None,
            email=email,
            password=hash_password(LARAVEL_DUMMY_PASSWORD),
            countryCode="+91",
            country="india",
            referral_token="",
            referrer_id=0,
            isActive=True,
            isDelete=False,
            created_at=now,
            updated_at=now,
        ))
        user_id = result.inserted_primary_key[0]
        await conn.execute(update(mysql.users).where(mysql.users.c.id == user_id).values(
            referral_token="REF" + number_to_character_string(user_id)))
        await conn.execute(mysql.user_roles.insert().values(
            userId=user_id, roleId=mysql.CUSTOMER_ROLE_ID, created_at=now, updated_at=now))
        await conn.execute(mysql.user_device_details.insert().values(
            userId=user_id, appId="1", created_at=now, updated_at=now))

        row = (await conn.execute(select(*_USER_COLUMNS).where(mysql.users.c.id == user_id))).first()
        return _to_schema(row)


async def set_email_if_missing(user_id: int, email: str) -> None:
    """Remember the delivery email on the account if it has none yet.

    Skipped when another account already uses that email: the app treats
    `users.email` as unique (addAppUser validates unique:users,email).
    """
    async with mysql.begin() as conn:
        taken = (await conn.execute(
            select(mysql.users.c.id).where(mysql.users.c.email == email, mysql.users.c.id != user_id)
        )).first()
        if taken:
            return
        await conn.execute(
            update(mysql.users)
            .where(mysql.users.c.id == user_id,
                   (mysql.users.c.email.is_(None)) | (mysql.users.c.email == ""))
            .values(email=email, updated_at=mysql.utcnow())
        )
