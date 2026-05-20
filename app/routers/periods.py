from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Period
from app.schemas import PeriodCreate, PeriodOut

router = APIRouter(prefix="/periods", tags=["periods"])


@router.get("/", response_model=list[PeriodOut])
async def list_periods(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Period)
        .where(Period.user_id == current_user.user_id)
        .order_by(Period.start_date)
    )
    return result.scalars().all()


@router.post("/", response_model=PeriodOut, status_code=status.HTTP_201_CREATED)
async def create_period(
    period: PeriodCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if period.end_date < period.start_date:
        raise HTTPException(
            status_code=400,
            detail="Дата окончания не может быть раньше даты начала",
        )
    new_period = Period(user_id=current_user.user_id, **period.model_dump())
    db.add(new_period)
    await db.commit()
    await db.refresh(new_period)
    return new_period


@router.delete("/{period_id}", status_code=status.HTTP_200_OK)
async def delete_period(
    period_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Period).where(
            Period.period_id == period_id,
            Period.user_id == current_user.user_id,
        )
    )
    period = result.scalar_one_or_none()
    if not period:
        raise HTTPException(status_code=404, detail="Период не найден")

    await db.delete(period)
    await db.commit()
    return {"detail": "Период удалён"}
