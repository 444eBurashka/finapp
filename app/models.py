import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey,
    Integer, Numeric, String, Text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), nullable=False, unique=True)
    email = Column(String(100), nullable=False, unique=True)
    hash = Column(String(255), nullable=False)
    preferred_period = Column(String(20), default="week")  # 'week', 'month'


class Payment(Base):
    __tablename__ = "payment"

    payment_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    name = Column(String(100), nullable=False)
    balance = Column(Numeric(14, 2), default=0)
    currency = Column(String(10), default="RUB")
    color = Column(String(20), default="#3B82F6")
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class Transaction(Base):
    __tablename__ = "transaction"

    transaction_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("payment.payment_id", ondelete="CASCADE"),
        nullable=False
    )
    amount = Column(Numeric(14, 2), nullable=False)
    operation_type = Column(String(20), nullable=False)  # 'income', 'expense', 'correction'
    created_at = Column(DateTime, default=datetime.utcnow)


class Category(Base):
    __tablename__ = "categories"

    category_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    name = Column(String(100), nullable=False)
    direction = Column(String(10), nullable=False)   # 'income', 'expense'
    chapter = Column(String(100), nullable=True)     # Глава/группа для группировки в UI


class Period(Base):
    __tablename__ = "period"

    period_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    name = Column(String(100), nullable=False)   # "Неделя 1", "Январь 2025"
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)


class Record(Base):
    __tablename__ = "records"

    record_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("categories.category_id", ondelete="SET NULL"),
        nullable=True
    )
    period_id = Column(
        UUID(as_uuid=True),
        ForeignKey("period.period_id", ondelete="CASCADE"),
        nullable=False
    )
    type = Column(String(10), nullable=False)       # 'income', 'expense'
    plan_fact = Column(String(10), nullable=False)  # 'plan', 'fact'
    amount = Column(Numeric(14, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    operation_date = Column(DateTime, nullable=True)  # Дата/время для факта


class Planned(Base):
    __tablename__ = "planned"

    planned_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )
    name = Column(String(100), nullable=False)
    target_amount = Column(Numeric(14, 2), nullable=False)
    target_date = Column(Date, nullable=False)
    status = Column(String(20), default="draft")  # draft, confirmed, applied, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)


class Strategy(Base):
    __tablename__ = "strategy"

    strategy_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    planned_id = Column(
        UUID(as_uuid=True),
        ForeignKey("planned.planned_id", ondelete="CASCADE"),
        nullable=False
    )
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    type = Column(String(20), nullable=False)       # 'balance', 'debt', 'deposit'
    decision = Column(String(20), nullable=True)    # 'approve', 'reject'
    monthly_load = Column(Numeric(14, 2), default=0)
    debt_amount = Column(Numeric(14, 2), default=0)
    grace_period_used = Column(Integer, default=0)
    deposit_used = Column(Numeric(14, 2), default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
