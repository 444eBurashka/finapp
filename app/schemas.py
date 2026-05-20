from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from datetime import datetime, date

from pydantic import BaseModel, EmailStr, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# Auth

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORMBase):
    user_id: UUID
    username: str
    email: EmailStr
    preferred_period: str


# Payment

class PaymentCreate(BaseModel):
    name: str
    balance: Decimal = Decimal("0")
    currency: str = "RUB"
    color: str = "#3B82F6"


class PaymentUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    is_active: Optional[bool] = None


class BalanceAdjust(BaseModel):
    """Тело запроса для ручной корректировки баланса."""
    new_balance: Decimal


class PaymentOut(ORMBase):
    payment_id: UUID
    name: str
    balance: Decimal
    currency: str
    color: str
    created_at: datetime
    is_active: bool


# Categories

class CategoryCreate(BaseModel):
    name: str
    direction: str   # 'income' / 'expense'
    chapter: Optional[str] = None


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    direction: Optional[str] = None
    chapter: Optional[str] = None


class CategoryOut(ORMBase):
    category_id: UUID
    name: str
    direction: str
    chapter: Optional[str]


# Period

class PeriodCreate(BaseModel):
    name: str
    start_date: date
    end_date: date


class PeriodOut(ORMBase):
    period_id: UUID
    name: str
    start_date: date
    end_date: date


# Records

class RecordCreate(BaseModel):
    category_id: UUID
    period_id: UUID
    type: str          # 'income' / 'expense'
    plan_fact: str     # 'plan' / 'fact'
    amount: Decimal
    operation_date: Optional[datetime] = None


class RecordOut(ORMBase):
    record_id: UUID
    category_id: Optional[UUID]
    period_id: UUID
    type: str
    plan_fact: str
    amount: Decimal
    created_at: datetime
    operation_date: Optional[datetime]


# Simulation

class PlannedCreate(BaseModel):
    name: str
    target_amount: Decimal
    target_date: date


class PlannedOut(ORMBase):
    planned_id: UUID
    name: str
    target_amount: Decimal
    target_date: date
    status: str
    created_at: datetime


class StrategyCreate(BaseModel):
    name: str
    description: Optional[str] = None
    type: str                        # 'balance', 'debt', 'deposit'
    decision: Optional[str] = None  # 'approve', 'reject'
    monthly_load: Decimal = Decimal("0")
    debt_amount: Decimal = Decimal("0")
    grace_period_used: int = 0
    deposit_used: Decimal = Decimal("0")


class StrategyOut(ORMBase):
    strategy_id: UUID
    name: str
    description: Optional[str]
    type: str
    decision: Optional[str]
    monthly_load: Decimal
    debt_amount: Decimal
    grace_period_used: int
    deposit_used: Decimal
    created_at: datetime


# Dashboard

class PeriodBalance(ORMBase):
    period_id: UUID
    period_name: str
    start_date: date
    end_date: date
    total_plan_income: Decimal
    total_fact_income: Decimal
    total_plan_expense: Decimal
    total_fact_expense: Decimal
    balance_plan: Decimal
    balance_fact: Decimal


class CategoryDetail(ORMBase):
    category_id: UUID
    name: str
    direction: str
    chapter: Optional[str]
    records: List[RecordOut]


class SimulationResult(BaseModel):
    """Результат расчёта краткосрочного плана."""
    planned_id: UUID
    name: str
    target_amount: Decimal
    simulated_balance: Decimal        # Расчётный баланс после применения плана
    is_deficit: bool                  # True если баланс отрицательный
    strategies: List[StrategyOut]
