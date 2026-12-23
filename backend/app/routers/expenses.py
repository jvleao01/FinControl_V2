from datetime import date as Date
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.deps import CurrentUser, Db, ViewOwner
from app.domain import add_months, normalize_name, split_installments
from app.fields import Category, Description, MonthRange, PastDate
from app.ledger import check_paid_invoices, invoice_totals, lock_cards
from app.models import CategoryRule, Expense, User
from app.money import PositiveCents
from app.routers.cards import BankOut, own_card

router = APIRouter(prefix="/api", tags=["expenses"])

PAGE_SIZE = 50


class ExpenseIn(BaseModel):
    description: Description
    amount_cents: PositiveCents
    date: PastDate
    card_id: int | None = None
    category: Category | None = None
    installments: int = Field(1, ge=1, le=48)


class ExpensePatch(BaseModel):
    description: Description = None
    category: Category = None
    amount_cents: PositiveCents = None
    date: PastDate = None
    card_id: int | None = None


class ExpenseCard(BaseModel):
    id: int
    nickname: str
    bank_name: str


class ExpenseOut(BaseModel):
    id: int
    description: str
    category: str
    amount_cents: int
    date: Date
    card: ExpenseCard | None
    installment_number: int
    installment_count: int

    @classmethod
    def of(cls, e: Expense) -> "ExpenseOut":
        card = e.card and ExpenseCard(
            id=e.card.id, nickname=e.card.nickname, bank_name=BankOut.of_card(e.card).name
        )
        return cls(
            id=e.id,
            description=e.description,
            category=e.category,
            amount_cents=e.amount_cents,
            date=e.date,
            card=card,
            installment_number=e.installment_number,
            installment_count=e.installment_count,
        )


class ExpensePage(BaseModel):
    items: list[ExpenseOut]
    total_count: int
    total_cents: int


class RuleOut(BaseModel):
    id: int
    normalized_name: str
    category: str


class RulePatch(BaseModel):
    category: Category


def find_rule(db: Db, user: User, name: str) -> CategoryRule | None:
    return db.scalar(
        select(CategoryRule).where(
            CategoryRule.user_id == user.id, CategoryRule.normalized_name == normalize_name(name)
        )
    )


def resolve_category(db: Db, user: User, description: str, chosen: str | None) -> str:
    """A regra existente sempre vence; sem regra, a escolha vira a regra."""
    if rule := find_rule(db, user, description):
        return rule.category
    if chosen is None:
        raise HTTPException(422, "Escolha o tipo de gasto. Na próxima vez ele será preenchido sozinho.")
    try:
        with db.begin_nested():
            db.add(CategoryRule(user_id=user.id, normalized_name=normalize_name(description), category=chosen))
    except IntegrityError:
        return find_rule(db, user, description).category
    return chosen


def own_group(db: Db, user: User, expense_id: int) -> tuple[Expense, list[Expense]]:
    """O gasto e todas as parcelas da mesma compra."""
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(404, "Gasto não encontrado.")
    group = db.scalars(
        select(Expense)
        .where(Expense.group_id == expense.group_id, Expense.user_id == user.id)
        .order_by(Expense.installment_number)
    )
    return expense, list(group)


@router.post("/expenses", status_code=201)
def create_expense(data: ExpenseIn, user: CurrentUser, db: Db) -> list[ExpenseOut]:
    if data.card_id is None and data.installments > 1:
        raise HTTPException(422, "Gasto no Pix não pode ser parcelado.")
    if data.amount_cents < data.installments:
        raise HTTPException(422, "O valor é pequeno demais para tantas parcelas.")
    if data.card_id is not None:
        own_card(db, user, data.card_id)
    category = resolve_category(db, user, data.description, data.category)
    group_id = str(uuid4())
    expenses = [
        Expense(
            user_id=user.id,
            card_id=data.card_id,
            description=data.description,
            category=category,
            amount_cents=amount,
            date=add_months(data.date, index),
            group_id=group_id,
            installment_number=index + 1,
            installment_count=data.installments,
        )
        for index, amount in enumerate(split_installments(data.amount_cents, data.installments))
    ]
    db.add_all(expenses)
    db.commit()
    return [ExpenseOut.of(expense) for expense in expenses]


@router.get("/expenses")
def list_expenses(
    owner: ViewOwner,
    db: Db,
    month: MonthRange,
    category: str | None = None,
    card_id: int | None = None,
    pix: bool = False,
    search: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
) -> ExpensePage:
    filters = [Expense.user_id == owner.id]
    if month:
        filters += [Expense.date >= month[0], Expense.date < month[1]]
    if category:
        filters.append(Expense.category == category)
    if card_id is not None:
        filters.append(Expense.card_id == card_id)
    if pix:
        filters.append(Expense.card_id.is_(None))
    if search and search.strip():
        filters.append(Expense.description.icontains(search.strip(), autoescape=True))
    count, total = db.execute(
        select(func.count(), func.coalesce(func.sum(Expense.amount_cents), 0)).where(*filters)
    ).one()
    items = db.scalars(
        select(Expense)
        .options(joinedload(Expense.card))
        .where(*filters)
        .order_by(Expense.date.desc(), Expense.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    return ExpensePage(items=[ExpenseOut.of(e) for e in items], total_count=count, total_cents=total)


@router.patch("/expenses/{expense_id}")
def update_expense(expense_id: int, data: ExpensePatch, user: CurrentUser, db: Db) -> ExpenseOut:
    expense, group = own_group(db, user, expense_id)
    changes = data.model_dump(exclude_unset=True)
    if len(group) > 1 and changes.keys() & {"amount_cents", "date", "card_id"}:
        raise HTTPException(
            422, "Em compra parcelada só dá para mudar descrição e tipo. Para o resto, exclua e lance de novo."
        )
    if changes.get("card_id") is not None and changes["card_id"] != expense.card_id:
        own_card(db, user, changes["card_id"])
    # O tipo so e reavaliado quando o nome muda; regra editada nao altera o historico.
    chosen = changes.pop("category", expense.category)
    description = changes.get("description", expense.description)
    if normalize_name(description) != normalize_name(expense.description):
        changes["category"] = resolve_category(db, user, description, chosen)
    cards = lock_cards(db, [expense.card_id, changes.get("card_id")])
    before = invoice_totals(db, cards)
    for item in group:
        for field, value in changes.items():
            setattr(item, field, value)
    check_paid_invoices(db, cards, before)
    db.commit()
    db.refresh(expense)
    return ExpenseOut.of(expense)


@router.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, user: CurrentUser, db: Db) -> None:
    _, group = own_group(db, user, expense_id)
    cards = lock_cards(db, [group[0].card_id])
    before = invoice_totals(db, cards)
    for item in group:
        db.delete(item)
    check_paid_invoices(db, cards, before)
    db.commit()


@router.get("/category-rules")
def list_rules(user: CurrentUser, db: Db) -> list[RuleOut]:
    rules = db.scalars(
        select(CategoryRule).where(CategoryRule.user_id == user.id).order_by(CategoryRule.normalized_name)
    )
    return [RuleOut(id=r.id, normalized_name=r.normalized_name, category=r.category) for r in rules]


@router.get("/category-rules/match")
def match_rule(user: CurrentUser, db: Db, name: Annotated[str, Query(max_length=120)]) -> dict[str, str | None]:
    rule = find_rule(db, user, name)
    return {"category": rule.category if rule else None}


@router.patch("/category-rules/{rule_id}")
def update_rule(rule_id: int, data: RulePatch, user: CurrentUser, db: Db) -> RuleOut:
    rule = db.scalar(select(CategoryRule).where(CategoryRule.id == rule_id, CategoryRule.user_id == user.id))
    if rule is None:
        raise HTTPException(404, "Regra não encontrada.")
    rule.category = data.category
    db.commit()
    return RuleOut(id=rule.id, normalized_name=rule.normalized_name, category=rule.category)
