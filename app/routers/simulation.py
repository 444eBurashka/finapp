from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Planned, Strategy, Record, Period, Category
from app.schemas import (
    PlannedCreate, PlannedOut,
    StrategyCreate, StrategyOut,
    SimulationResult,
)

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/planned", response_model=PlannedOut, status_code=status.HTTP_201_CREATED)
async def create_planned(
    planned: PlannedCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """UC-04: Создать краткосрочный план для моделирования."""
    new_planned = Planned(user_id=current_user.user_id, **planned.model_dump())
    db.add(new_planned)
    await db.commit()
    await db.refresh(new_planned)
    return new_planned


@router.get("/planned", response_model=list[PlannedOut])
async def list_planned(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Planned).where(Planned.user_id == current_user.user_id)
        .order_by(Planned.created_at.desc())
    )
    return result.scalars().all()


@router.post(
    "/planned/{planned_id}/strategy",
    response_model=StrategyOut,
    status_code=status.HTTP_201_CREATED,
)
async def add_strategy(
    planned_id: UUID,
    strategy: StrategyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Planned).where(
            Planned.planned_id == planned_id,
            Planned.user_id == current_user.user_id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="План не найден")

    new_strategy = Strategy(planned_id=planned_id, **strategy.model_dump())
    db.add(new_strategy)
    await db.commit()
    await db.refresh(new_strategy)
    return new_strategy


@router.get("/planned/{planned_id}/calculate", response_model=SimulationResult)
async def calculate_simulation(
    planned_id: UUID,
    period_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    UC-04: Рассчитать баланс после применения плана к периоду.
    Показывает положительный или отрицательный итог без изменения бюджета.
    """
    planned_result = await db.execute(
        select(Planned).where(
            Planned.planned_id == planned_id,
            Planned.user_id == current_user.user_id,
        )
    )
    planned = planned_result.scalar_one_or_none()
    if not planned:
        raise HTTPException(status_code=404, detail="План не найден")

    strat_result = await db.execute(
        select(Strategy).where(Strategy.planned_id == planned_id)
    )
    strategies = strat_result.scalars().all()

    # Текущий баланс периода из Records
    income_q = await db.execute(
        select(func.coalesce(func.sum(Record.amount), 0)).where(
            Record.user_id == current_user.user_id,
            Record.period_id == period_id,
            Record.type == "income",
        )
    )
    expense_q = await db.execute(
        select(func.coalesce(func.sum(Record.amount), 0)).where(
            Record.user_id == current_user.user_id,
            Record.period_id == period_id,
            Record.type == "expense",
        )
    )
    current_balance = income_q.scalar() - expense_q.scalar()

    # Прибавляем нагрузку из стратегий
    simulated_expense = sum(
        s.monthly_load for s in strategies if s.decision == "approve"
    )
    simulated_balance = current_balance - simulated_expense

    return SimulationResult(
        planned_id=planned.planned_id,
        name=planned.name,
        target_amount=planned.target_amount,
        simulated_balance=simulated_balance,
        is_deficit=simulated_balance < 0,
        strategies=[StrategyOut.model_validate(s) for s in strategies],
    )


@router.post("/planned/{planned_id}/apply")
async def apply_simulation(
    planned_id: UUID,
    period_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    UC-04: Перенести подтверждённый план в действующий бюджет.
    Создаёт Records (plan) на основе одобренных стратегий.
    """
    planned_result = await db.execute(
        select(Planned).where(
            Planned.planned_id == planned_id,
            Planned.user_id == current_user.user_id,
        )
    )
    planned = planned_result.scalar_one_or_none()
    if not planned:
        raise HTTPException(status_code=404, detail="План не найден")

    period_result = await db.execute(
        select(Period).where(
            Period.period_id == period_id,
            Period.user_id == current_user.user_id,
        )
    )
    if not period_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Период не найден")

    strat_result = await db.execute(
        select(Strategy).where(
            Strategy.planned_id == planned_id,
            Strategy.decision == "approve",
        )
    )
    strategies = strat_result.scalars().all()

    created_count = 0
    for strat in strategies:
        cat_name = {
            "debt": "Погашение кредита",
            "deposit": "Пополнение накоплений",
            "balance": "Крупная покупка",
        }.get(strat.type, "Прочие расходы")

        cat_result = await db.execute(
            select(Category).where(
                Category.user_id == current_user.user_id,
                Category.name == cat_name,
            )
        )
        cat = cat_result.scalar_one_or_none()
        if not cat:
            cat = Category(
                user_id=current_user.user_id,
                name=cat_name,
                direction="expense",
                chapter="Моделирование",
            )
            db.add(cat)
            await db.flush()

        record = Record(
            user_id=current_user.user_id,
            category_id=cat.category_id,
            period_id=period_id,
            type="expense",
            plan_fact="plan",
            amount=strat.monthly_load,
        )
        db.add(record)
        created_count += 1

    # Обновить статус плана
    planned.status = "applied"
    await db.commit()

    return {"detail": f"План применён, создано записей: {created_count}"}
