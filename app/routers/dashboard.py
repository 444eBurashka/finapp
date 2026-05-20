from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Record, Period, Category, Payment
from app.schemas import PeriodBalance, CategoryDetail, RecordOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
async def get_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Главная страница: общий баланс всех платёжных средств."""
    wallet_q = await db.execute(
        select(func.coalesce(func.sum(Payment.balance), 0)).where(
            Payment.user_id == current_user.user_id,
            Payment.is_active == True,
        )
    )
    total_balance = wallet_q.scalar()
    return {"total_wallet_balance": total_balance}


@router.get("/balances", response_model=list[PeriodBalance])
async def get_period_balances(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Балансы по всем периодам для отображения таблицы бюджета."""
    periods_result = await db.execute(
        select(Period)
        .where(Period.user_id == current_user.user_id)
        .order_by(Period.start_date)
    )
    periods = periods_result.scalars().all()

    result = []
    for period in periods:
        sums = {}
        for plan_fact in ("plan", "fact"):
            for rtype in ("income", "expense"):
                q = await db.execute(
                    select(func.coalesce(func.sum(Record.amount), Decimal("0"))).where(
                        Record.user_id == current_user.user_id,
                        Record.period_id == period.period_id,
                        Record.plan_fact == plan_fact,
                        Record.type == rtype,
                    )
                )
                sums[f"{plan_fact}_{rtype}"] = q.scalar() or Decimal("0")

        result.append(
            PeriodBalance(
                period_id=period.period_id,
                period_name=period.name,
                start_date=period.start_date,
                end_date=period.end_date,
                total_plan_income=sums["plan_income"],
                total_fact_income=sums["fact_income"],
                total_plan_expense=sums["plan_expense"],
                total_fact_expense=sums["fact_expense"],
                balance_plan=sums["plan_income"] - sums["plan_expense"],
                balance_fact=sums["fact_income"] - sums["fact_expense"],
            )
        )
    return result


@router.get("/category-detail/{category_id}", response_model=CategoryDetail)
async def get_category_detail(
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cat_result = await db.execute(
        select(Category).where(
            Category.category_id == category_id,
            Category.user_id == current_user.user_id,
        )
    )
    cat = cat_result.scalar_one_or_none()
    if not cat:
        raise HTTPException(status_code=404, detail="Статья не найдена")

    records_result = await db.execute(
        select(Record)
        .where(
            Record.user_id == current_user.user_id,
            Record.category_id == category_id,
        )
        .order_by(Record.operation_date.desc().nullslast(), Record.created_at.desc())
    )
    records = records_result.scalars().all()

    return CategoryDetail(
        category_id=cat.category_id,
        name=cat.name,
        direction=cat.direction,
        chapter=cat.chapter,
        records=[RecordOut.model_validate(r) for r in records],
    )
