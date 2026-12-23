from datetime import date as Date
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.deps import CurrentUser, Db, ViewOwner
from app.fields import Description, MonthRange, PastDate
from app.models import Income, User
from app.money import PositiveCents

router = APIRouter(prefix="/api/incomes", tags=["incomes"])

PAGE_SIZE = 50
Kind = Literal["salary", "transfer", "other"]


class IncomeIn(BaseModel):
    kind: Kind
    description: Description
    amount_cents: PositiveCents
    date: PastDate


class IncomePatch(BaseModel):
    kind: Kind = None
    description: Description = None
    amount_cents: PositiveCents = None
    date: PastDate = None


class IncomeOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    kind: str
    description: str
    amount_cents: int
    date: Date


class IncomePage(BaseModel):
    items: list[IncomeOut]
    total_count: int
    total_cents: int


def own_income(db: Db, user: User, income_id: int) -> Income:
    income = db.scalar(select(Income).where(Income.id == income_id, Income.user_id == user.id))
    if income is None:
        raise HTTPException(404, "Entrada não encontrada.")
    return income


@router.get("")
def list_incomes(
    owner: ViewOwner, db: Db, month: MonthRange, page: Annotated[int, Query(ge=1, le=100_000)] = 1
) -> IncomePage:
    filters = [Income.user_id == owner.id]
    if month:
        filters += [Income.date >= month[0], Income.date < month[1]]
    count, total = db.execute(
        select(func.count(), func.coalesce(func.sum(Income.amount_cents), 0)).where(*filters)
    ).one()
    items = db.scalars(
        select(Income)
        .where(*filters)
        .order_by(Income.date.desc(), Income.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return IncomePage(items=list(items), total_count=count, total_cents=total)


@router.post("", status_code=201)
def create_income(data: IncomeIn, user: CurrentUser, db: Db) -> IncomeOut:
    income = Income(user_id=user.id, **data.model_dump())
    db.add(income)
    db.commit()
    return IncomeOut.model_validate(income)


@router.patch("/{income_id}")
def update_income(income_id: int, data: IncomePatch, user: CurrentUser, db: Db) -> IncomeOut:
    income = own_income(db, user, income_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(income, field, value)
    db.commit()
    return IncomeOut.model_validate(income)


@router.delete("/{income_id}", status_code=204)
def delete_income(income_id: int, user: CurrentUser, db: Db) -> None:
    db.delete(own_income(db, user, income_id))
    db.commit()
