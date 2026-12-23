from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from app import ledger
from app.clock import today
from app.deps import Db, ViewOwner
from app.routers.cards import CardOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


class InvoiceOut(BaseModel):
    model_config = {"from_attributes": True}

    closing_date: date
    due_date: date
    remaining_cents: int


class CardSummary(BaseModel):
    card: CardOut
    debt_cents: int
    next_invoice: InvoiceOut | None


class FlowMonth(BaseModel):
    month: str
    in_cents: int
    out_cents: int


class CategoryTotal(BaseModel):
    category: str
    amount_cents: int


class Upcoming(BaseModel):
    card_id: int
    due_date: date
    remaining_cents: int


class DashboardOut(BaseModel):
    month: str
    spent_cents: int
    previous_spent_cents: int
    available_cents: int
    open_invoices_cents: int
    total_cents: int
    saved_cents: int
    cards: list[CardSummary]
    flow: list[FlowMonth]
    by_category: list[CategoryTotal]
    upcoming: list[Upcoming]


@router.get("")
def get_dashboard(owner: ViewOwner, db: Db) -> DashboardOut:
    data = ledger.dashboard(db, owner, today())
    for row in data["cards"]:
        row["card"] = CardOut.of(row["card"])
    return DashboardOut.model_validate(data)
