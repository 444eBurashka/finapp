from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Record, Period

router = APIRouter(prefix="/planning", tags=["planning"])


@router.get("/year-table")
async def get_year_table(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    UC-01: Годовая таблица бюджета.
    Возвращает список периодов с плановыми и фактическими суммами.
    """
    periods_result = await db.execute(
        select(Period)
        .where(Period.user_id == current_user.user_id)
        .order_by(Period.start_date)
    )
    periods = periods_result.scalars().all()

    table = []
    for period in periods:
        sums = {}
        for plan_fact in ("plan", "fact"):
            for rtype in ("income", "expense"):
                q = await db.execute(
                    select(func.coalesce(func.sum(Record.amount), 0)).where(
                        Record.user_id == current_user.user_id,
                        Record.period_id == period.period_id,
                        Record.plan_fact == plan_fact,
                        Record.type == rtype,
                    )
                )
                sums[f"{plan_fact}_{rtype}"] = q.scalar()

        plan_balance = sums["plan_income"] - sums["plan_expense"]
        fact_balance = sums["fact_income"] - sums["fact_expense"]

        table.append({
            "period_id": period.period_id,
            "period_name": period.name,
            "start_date": period.start_date,
            "end_date": period.end_date,
            "plan_income": sums["plan_income"],
            "plan_expense": sums["plan_expense"],
            "fact_income": sums["fact_income"],
            "fact_expense": sums["fact_expense"],
            "plan_balance": plan_balance,
            "fact_balance": fact_balance,
            "is_deficit": plan_balance < 0,
        })
    return table
