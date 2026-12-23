"""Consultas de saldo, divida e faturas."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date

from fastapi import HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, aliased

from app.domain import add_months, allocate_payments, closing_date_for, day_in_month, due_date_for
from app.models import Card, Expense, Income, InvoicePayment, User


@dataclass(frozen=True)
class Invoice:
    closing_date: date
    due_date: date
    remaining_cents: int


def _sum(db: Session, column, *filters) -> int:
    return int(db.scalar(select(func.coalesce(func.sum(column), 0)).where(*filters)))


def card_debt(db: Session, card_id: int) -> int:
    spent = _sum(db, Expense.amount_cents, Expense.card_id == card_id)
    return spent - _sum(db, InvoicePayment.amount_cents, InvoicePayment.card_id == card_id)


def available(db: Session, user: User) -> int:
    return (
        user.opening_balance_cents
        + _sum(db, Income.amount_cents, Income.user_id == user.id)
        - _sum(db, Expense.amount_cents, Expense.user_id == user.id, Expense.card_id.is_(None))
        - _sum(db, InvoicePayment.amount_cents, InvoicePayment.payer_id == user.id)
    )


def _invoice_closing(purchase: date, installment: int, closing_day: int) -> date:
    """Cada parcela cai na fatura seguinte a da anterior, mesmo no fim do mes."""
    first = closing_date_for(purchase, closing_day)
    month = add_months(first.replace(day=1), installment - 1)
    return day_in_month(month.year, month.month, closing_day)


def invoices_by_card(db: Session, cards: Sequence[Card]) -> dict[int, list[Invoice]]:
    """Faturas ainda nao quitadas de cada cartao, da mais antiga para a mais nova."""
    ids = [card.id for card in cards]
    first = aliased(Expense)
    spent = db.execute(
        select(Expense.card_id, first.date, Expense.installment_number, func.sum(Expense.amount_cents))
        .join(first, and_(first.group_id == Expense.group_id, first.installment_number == 1))
        .where(Expense.card_id.in_(ids))
        .group_by(Expense.card_id, first.date, Expense.installment_number)
    ).all()
    payments = db.execute(
        select(InvoicePayment.card_id, func.sum(InvoicePayment.amount_cents))
        .where(InvoicePayment.card_id.in_(ids))
        .group_by(InvoicePayment.card_id)
    ).all()
    paid = {card_id: int(cents) for card_id, cents in payments}
    closing_days = {card.id: card.closing_day for card in cards}
    totals: dict[int, dict[date, int]] = {card_id: defaultdict(int) for card_id in ids}
    for card_id, purchase, installment, cents in spent:
        totals[card_id][_invoice_closing(purchase, installment, closing_days[card_id])] += int(cents)
    return {
        card.id: [
            Invoice(closing, due_date_for(closing, card.due_day), remaining)
            for closing, remaining in allocate_payments(totals[card.id], paid.get(card.id, 0)).items()
            if remaining > 0
        ]
        for card in cards
    }


def open_invoices(db: Session, card: Card) -> list[Invoice]:
    return invoices_by_card(db, [card])[card.id]


def lock_cards(db: Session, card_ids: Iterable[int | None]) -> list[Card]:
    """Trava em ordem fixa, para duas requisicoes nao esperarem uma pela outra."""
    ids = sorted({card_id for card_id in card_ids if card_id is not None})
    if not ids:
        return []
    query = select(Card).where(Card.id.in_(ids)).order_by(Card.id).with_for_update(of=Card)
    return list(db.scalars(query.execution_options(populate_existing=True)))


def check_cards(db: Session, cards: Iterable[Card]) -> None:
    """Chamar apos alterar gastos ou pagamentos, antes do commit."""
    db.flush()
    for card in cards:
        debt = card_debt(db, card.id)
        if card.archived and debt != 0:
            db.rollback()
            raise HTTPException(409, "Este cartão foi excluído e seus valores não podem mais mudar.")
        if debt < 0:
            db.rollback()
            raise HTTPException(409, "Esta fatura já foi paga. Remova o pagamento antes de alterar o gasto.")
