from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, Payment
from app.schemas import PaymentCreate, PaymentUpdate, PaymentOut, BalanceAdjust

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("/", response_model=list[PaymentOut])
async def list_payments(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment).where(
            Payment.user_id == current_user.user_id,
            Payment.is_active == True,
        )
    )
    return result.scalars().all()


@router.post("/", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    new_payment = Payment(user_id=current_user.user_id, **payment.model_dump())
    db.add(new_payment)
    await db.commit()
    await db.refresh(new_payment)
    return new_payment


@router.put("/{payment_id}", response_model=PaymentOut)
async def update_payment(
    payment_id: UUID,
    payment_data: PaymentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Payment).where(
            Payment.payment_id == payment_id,
            Payment.user_id == current_user.user_id,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Платёжное средство не найдено")

    for field, value in payment_data.model_dump(exclude_unset=True).items():
        setattr(payment, field, value)
    await db.commit()
    await db.refresh(payment)
    return payment


@router.put("/{payment_id}/balance", response_model=PaymentOut)
async def adjust_balance(
    payment_id: UUID,
    body: BalanceAdjust,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """UC-03: Ручная корректировка баланса после сверки с банком."""
    result = await db.execute(
        select(Payment).where(
            Payment.payment_id == payment_id,
            Payment.user_id == current_user.user_id,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Платёжное средство не найдено")

    payment.balance = body.new_balance
    await db.commit()
    await db.refresh(payment)
    return payment


@router.delete("/{payment_id}", status_code=status.HTTP_200_OK)
async def delete_payment(
    payment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Мягкое удаление: is_active = False."""
    result = await db.execute(
        select(Payment).where(
            Payment.payment_id == payment_id,
            Payment.user_id == current_user.user_id,
        )
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise HTTPException(status_code=404, detail="Платёжное средство не найдено")

    payment.is_active = False
    await db.commit()
    return {"detail": "Платёжное средство удалено"}
