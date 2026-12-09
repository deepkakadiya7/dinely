"""Database layer — async SQLAlchemy over Neon/Supabase Postgres.

Multi-tenant: every row hangs off a `restaurant_id`, so one deployment serves
many restaurants (Phase 4 super-admin portal).

Set DATABASE_URL to your Neon connection string, e.g.
  postgresql+asyncpg://user:pass@ep-xxx.aws.neon.tech/neondb
(Use the `+asyncpg` driver and drop any `?sslmode=require` — asyncpg handles SSL.)
"""
from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, func,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "")


def _normalize(url: str) -> str:
    # Accept plain postgres URLs and coerce to the asyncpg driver.
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    # asyncpg rejects libpq's sslmode query arg.
    if "?" in url:
        url = url.split("?", 1)[0]
    return url


# Engine is created lazily so the app imports fine with no DATABASE_URL (e.g. in tests).
engine = create_async_engine(_normalize(DATABASE_URL), echo=False, pool_pre_ping=True) if DATABASE_URL else None
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False) if engine else None


class Base(DeclarativeBase):
    pass


class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    city: Mapped[str] = mapped_column(String(80), default="")
    gst_rate: Mapped[float] = mapped_column(Float, default=0.05)
    delivery_fee: Mapped[int] = mapped_column(Integer, default=30)
    free_delivery_above: Mapped[int] = mapped_column(Integer, default=299)
    wa_phone: Mapped[str] = mapped_column(String(24), default="")      # owner WhatsApp number (with country code)
    wa_apikey: Mapped[str] = mapped_column(String(64), default="")     # CallMeBot api key
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    items: Mapped[list["MenuItem"]] = relationship(back_populates="restaurant")


class MenuItem(Base):
    __tablename__ = "menu_items"
    pk: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    id: Mapped[str] = mapped_column(String(64), index=True)  # slug, unique per restaurant
    name_en: Mapped[str] = mapped_column(String(120))
    name_hi: Mapped[str] = mapped_column(String(120), default="")
    name_gu: Mapped[str] = mapped_column(String(120), default="")
    price: Mapped[int] = mapped_column(Integer)
    veg: Mapped[bool] = mapped_column(Boolean, default=True)
    jain: Mapped[bool] = mapped_column(Boolean, default=False)
    category: Mapped[str] = mapped_column(String(40), default="")
    emoji: Mapped[str] = mapped_column(String(8), default="")
    sold30d: Mapped[int] = mapped_column(Integer, default=0)
    available: Mapped[bool] = mapped_column(Boolean, default=True)
    cost: Mapped[int] = mapped_column(Integer, default=0)  # real cost per item; 0 => use category-default margin

    restaurant: Mapped["Restaurant"] = relationship(back_populates="items")


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(16), index=True)  # SG123456
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    customer_name: Mapped[str] = mapped_column(String(120), default="")
    customer_phone: Mapped[str] = mapped_column(String(24), default="")
    address: Mapped[str] = mapped_column(Text, default="")
    order_type: Mapped[str] = mapped_column(String(16), default="delivery")  # delivery/takeaway/dine-in
    source: Mapped[str] = mapped_column(String(16), default="website")        # website/ai-call/phone/dine-in
    status: Mapped[str] = mapped_column(String(16), default="new")            # new/preparing/ready/done/rejected
    lang: Mapped[str] = mapped_column(String(4), default="en")
    subtotal: Mapped[int] = mapped_column(Integer, default=0)
    gst: Mapped[int] = mapped_column(Integer, default=0)
    delivery: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    item_id: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(160))
    unit_price: Mapped[int] = mapped_column(Integer)
    qty: Mapped[int] = mapped_column(Integer, default=1)
    is_combo: Mapped[bool] = mapped_column(Boolean, default=False)

    order: Mapped["Order"] = relationship(back_populates="items")


class Owner(Base):
    __tablename__ = "owners"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    pw_hash: Mapped[str] = mapped_column(String(256))
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AdminUser(Base):
    """Platform super-admin (you). One row, set up once from the admin portal."""
    __tablename__ = "admin_users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    pw_hash: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ComboStat(Base):
    """Online-learning signal for the combo bandit: per restaurant + context
    (hero category × daypart) × offered add-on, how often it was offered vs accepted."""
    __tablename__ = "combo_stats"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    ctx: Mapped[str] = mapped_column(String(48), index=True)   # "<hero_category>|<daypart>"
    boost_id: Mapped[str] = mapped_column(String(64))
    offers: Mapped[int] = mapped_column(Integer, default=0)
    accepts: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (UniqueConstraint("restaurant_id", "ctx", "boost_id", name="uq_combostat"),)


class Subscription(Base):
    """Per-restaurant billing state (Phase 5b). One row per tenant."""
    __tablename__ = "subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), unique=True, index=True)
    plan: Mapped[str] = mapped_column(String(24), default="trial")          # trial/starter/pro/business
    status: Mapped[str] = mapped_column(String(16), default="trialing")     # trialing/active/past_due/cancelled
    rzp_order_id: Mapped[str] = mapped_column(String(64), default="")
    rzp_payment_id: Mapped[str] = mapped_column(String(64), default="")
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Call(Base):
    __tablename__ = "calls"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"), index=True)
    caller: Mapped[str] = mapped_column(String(24), default="")
    lang: Mapped[str] = mapped_column(String(12), default="")
    duration_s: Mapped[int] = mapped_column(Integer, default=0)
    outcome: Mapped[str] = mapped_column(String(32), default="")
    sentiment: Mapped[str] = mapped_column(String(12), default="")
    order_value: Mapped[int] = mapped_column(Integer, default=0)
    transcript: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


async def init_models() -> None:
    """Create tables if they don't exist (dev convenience; use schema.sql in prod)."""
    if engine is None:
        raise RuntimeError("DATABASE_URL is not set")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # lightweight migration: add menu_items.cost to pre-existing tables
    async with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            await conn.exec_driver_sql("ALTER TABLE menu_items ADD COLUMN IF NOT EXISTS cost INTEGER DEFAULT 0")
        else:  # sqlite (tests)
            res = await conn.exec_driver_sql("PRAGMA table_info(menu_items)")
            if "cost" not in [r[1] for r in res.fetchall()]:
                await conn.exec_driver_sql("ALTER TABLE menu_items ADD COLUMN cost INTEGER DEFAULT 0")
    # lightweight migration: add restaurants.wa_phone / wa_apikey (WhatsApp alerts)
    async with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            await conn.exec_driver_sql("ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS wa_phone VARCHAR(24) DEFAULT ''")
            await conn.exec_driver_sql("ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS wa_apikey VARCHAR(64) DEFAULT ''")
        else:  # sqlite (tests)
            res = await conn.exec_driver_sql("PRAGMA table_info(restaurants)")
            cols = [r[1] for r in res.fetchall()]
            if "wa_phone" not in cols:
                await conn.exec_driver_sql("ALTER TABLE restaurants ADD COLUMN wa_phone VARCHAR(24) DEFAULT ''")
            if "wa_apikey" not in cols:
                await conn.exec_driver_sql("ALTER TABLE restaurants ADD COLUMN wa_apikey VARCHAR(64) DEFAULT ''")
