"""
MySQL access for the website backend (SQLAlchemy Core, async).

The website shares the mobile app's database, which the Laravel backend
(C:\\Astroway\\backend) owns. Rules:

* Laravel tables (`users`, `user_roles`, `user_device_details`, `systemflag`)
  are declared here with only the columns we read or write. Their schema is
  managed by Laravel; never create or alter them from Python.
* Website-owned tables are prefixed `web_`. Their production DDL lives in
  Backend/db/migrations/*.sql; the definitions below must match it.

Usage:
    from app.db import mysql
    async with mysql.begin() as conn:
        row = (await conn.execute(select(mysql.users)...)).first()
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator, Optional

from sqlalchemy import (
    JSON, BigInteger, Boolean, Column, DateTime, Integer, MetaData,
    Numeric, String, Table, Text, Time, Date,
)
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from app.core.config import MYSQL_URL

metadata = MetaData()

# BIGINT UNSIGNED AUTO_INCREMENT in MySQL; plain INTEGER on SQLite (tests) so
# autoincrement works there.
_Id = BigInteger().with_variant(Integer(), "sqlite")


def utcnow() -> datetime:
    """Naive UTC timestamp (Laravel's default app timezone is UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ── Laravel-owned tables (subset of columns) ─────────────────────────────────

users = Table(
    "users", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("name", String(50)),
    Column("contactNo", String(50)),
    Column("email", String(255)),
    Column("password", String(255)),
    Column("birthDate", Date),
    Column("birthTime", Time),
    Column("birthPlace", String(50)),
    Column("country", String(45), nullable=False, default="india"),
    Column("countryCode", String(45), nullable=False, default="+91"),
    Column("referral_token", String(100)),
    Column("referrer_id", Integer, default=0),
    Column("isActive", Boolean, nullable=False, default=True),
    Column("isDelete", Boolean, nullable=False, default=False),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
    Column("deleted_at", DateTime),
)

user_roles = Table(
    "user_roles", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("userId", BigInteger, nullable=False),
    Column("roleId", BigInteger, nullable=False),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

user_device_details = Table(
    "user_device_details", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("userId", BigInteger, nullable=False),
    Column("appId", String(20), nullable=False),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

systemflag = Table(
    "systemflag", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(45)),
    Column("value", Text),
)

LARAVEL_TABLES = (users, user_roles, user_device_details, systemflag)

# Laravel role id for app customers (see UserController::addAppUser).
CUSTOMER_ROLE_ID = 3


# ── Website-owned tables (DDL: Backend/db/migrations/001_web_tables.sql) ──────

web_orders = Table(
    "web_orders", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("order_id", String(64), nullable=False, unique=True),
    Column("user_id", BigInteger, nullable=False, index=True),
    Column("product", String(40), nullable=False),
    Column("amount", Numeric(10, 2), nullable=False),
    Column("currency", String(8), nullable=False, default="INR"),
    Column("status", String(20), nullable=False, default="created"),
    Column("payment_id", String(64)),
    Column("birth_details", JSON),
    Column("delivery_email", String(255)),
    Column("report_status", String(20), nullable=False, default="not_applicable"),
    Column("report_path", String(500)),
    Column("report_error", Text),
    Column("created_at", DateTime, nullable=False, default=utcnow),
    Column("updated_at", DateTime, nullable=False, default=utcnow, onupdate=utcnow),
)

web_otp_codes = Table(
    "web_otp_codes", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("phone", String(32), nullable=False, index=True),
    Column("otp_hash", String(64), nullable=False),
    Column("attempts", Integer, nullable=False, default=0),
    Column("expires_at", DateTime, nullable=False),
    Column("consumed_at", DateTime),
    Column("created_at", DateTime, nullable=False, default=utcnow),
)

web_consultations = Table(
    "web_consultations", metadata,
    Column("id", _Id, primary_key=True, autoincrement=True),
    Column("user_id", BigInteger, nullable=False, index=True),
    Column("details", JSON, nullable=False),
    Column("created_at", DateTime, nullable=False, default=utcnow),
)

WEB_TABLES = (web_orders, web_otp_codes, web_consultations)


# ── Engine ────────────────────────────────────────────────────────────────────

_engine: Optional[AsyncEngine] = None


def init_engine(url: Optional[str] = None, **kwargs) -> AsyncEngine:
    """Create (or replace) the process-wide engine. Tests pass a SQLite URL."""
    global _engine
    url = url or MYSQL_URL
    if not url:
        raise RuntimeError(
            "MYSQL_URL is not set (see Backend/.env.example), e.g. "
            "mysql+aiomysql://user:pass@127.0.0.1:3307/astrotechwealth"
        )
    if url.startswith("mysql"):
        # Recycle before MySQL's wait_timeout and check connections on checkout.
        kwargs.setdefault("pool_pre_ping", True)
        kwargs.setdefault("pool_recycle", 1800)
    _engine = create_async_engine(url, **kwargs)
    return _engine


def get_engine() -> AsyncEngine:
    return _engine or init_engine()


@asynccontextmanager
async def begin() -> AsyncIterator[AsyncConnection]:
    """A connection inside a transaction (commits on success, rolls back on error)."""
    async with get_engine().begin() as conn:
        yield conn


async def dispose() -> None:
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
