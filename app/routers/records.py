from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Record, Category, Period
from app.schemas import RecordCreate, RecordOut

router = APIRouter(prefix="/records", tags=["records"])


@router.post("/", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
async def create_record(
    record: RecordCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cat_result = await db.execute(
        select(Category).where(
            Category.category_id == record.category_id,
            Category.user_id == current_user.user_id,
        )
    )
    if not cat_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Указана несуществующая статья")

    per_result = await db.execute(
        select(Period).where(
            Period.period_id == record.period_id,
            Period.user_id == current_user.user_id,
        )
    )
    if not per_result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Указан несуществующий период")

    op_date = record.operation_date
    if record.plan_fact == "fact" and op_date is None:
        op_date = datetime.utcnow()

    new_record = Record(
        user_id=current_user.user_id,
        category_id=record.category_id,
        period_id=record.period_id,
        type=record.type,
        plan_fact=record.plan_fact,
        amount=record.amount,
        operation_date=op_date,
    )
    db.add(new_record)
    await db.commit()
    await db.refresh(new_record)
    return new_record


@router.get("/period/{period_id}", response_model=list[RecordOut])
async def get_records_by_period(
    period_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Record).where(
            Record.user_id == current_user.user_id,
            Record.period_id == period_id,
        )
    )
    return result.scalars().all()


@router.get("/category/{category_id}", response_model=list[RecordOut])
async def get_records_by_category(
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Record).where(
            Record.user_id == current_user.user_id,
            Record.category_id == category_id,
        ).order_by(Record.operation_date.desc().nullslast())
    )
    return result.scalars().all()


@router.delete("/{record_id}", status_code=status.HTTP_200_OK)
async def delete_record(
    record_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Record).where(
            Record.record_id == record_id,
            Record.user_id == current_user.user_id,
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="Запись не найдена")

    await db.delete(record)
    await db.commit()
    return {"detail": "Запись удалена"}
