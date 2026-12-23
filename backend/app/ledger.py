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


def invoice_totals(db: Session, cards: Sequence[Card]) -> dict[int, dict[date, int]]:
    """Total de cada fatura por data de fechamento, sem descontar pagamentos."""
    first = aliased(Expense)
    spent = db.execute(
        select(Expense.card_id, first.date, Expense.installment_number, func.sum(Expense.amount_cents))
        .join(first, and_(first.group_id == Expense.group_id, first.installment_number == 1))
        .where(Expense.card_id.in_([card.id for card in cards]))
        .group_by(Expense.card_id, first.date, Expense.installment_number)
    ).all()
    closing_days = {card.id: card.closing_day for card in cards}
    totals: dict[int, dict[date, int]] = {card.id: defaultdict(int) for card in cards}
    for card_id, purchase, installment, cents in spent:
        totals[card_id][_invoice_closing(purchase, installment, closing_days[card_id])] += int(cents)
    return totals


def paid_by_card(db: Session, cards: Sequence[Card]) -> dict[int, int]:
    rows = db.execute(
        select(InvoicePayment.card_id, func.sum(InvoicePayment.amount_cents))
        .where(InvoicePayment.card_id.in_([card.id for card in cards]))
        .group_by(InvoicePayment.card_id)
    ).all()
    return {card_id: int(cents) for card_id, cents in rows}


def invoices_by_card(db: Session, cards: Sequence[Card]) -> dict[int, list[Invoice]]:
    """Faturas ainda nao quitadas de cada cartao, da mais antiga para a mais nova."""
    totals, paid = invoice_totals(db, cards), paid_by_card(db, cards)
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


def _total_until(invoices: dict[date, int], closing: date) -> int:
    return sum(cents for day, cents in invoices.items() if day <= closing)


def check_archived(db: Session, cards: Iterable[Card]) -> None:
    """Cartao excluido some das telas, entao nao pode voltar a ter divida."""
    db.flush()
    if any(card.archived and card_debt(db, card.id) != 0 for card in cards):
        db.rollback()
        raise HTTPException(409, "Este cartão foi excluído e seus valores não podem mais mudar.")


def check_paid_invoices(db: Session, cards: Sequence[Card], before: dict[int, dict[date, int]]) -> None:
    """Impede que a mudanca de um gasto jogue dinheiro ja pago para outra fatura.

    `before` e o resultado de invoice_totals antes da mudanca.
    """
    check_archived(db, cards)
    after, paid = invoice_totals(db, cards), paid_by_card(db, cards)
    for card in cards:
        for closing in before[card.id]:
            covered = min(paid.get(card.id, 0), _total_until(before[card.id], closing))
            if _total_until(after[card.id], closing) < covered:
                db.rollback()
                raise HTTPException(
                    409,
                    "Esta fatura já foi paga. Remova o pagamento antes de alterar o gasto. "
                    "Se foi o parceiro que pagou, só o parceiro pode remover.",
                )


FLOW_MONTHS = 6


def _by_month(db: Session, model, since: date, *filters) -> dict[str, int]:
    """Soma por mes em Python sobre totais diarios, para servir a qualquer banco SQL."""
    rows = db.execute(
        select(model.date, func.sum(model.amount_cents)).where(model.date >= since, *filters).group_by(model.date)
    )
    totals: dict[str, int] = defaultdict(int)
    for day, cents in rows:
        totals[f"{day:%Y-%m}"] += int(cents)
    return totals


def dashboard(db: Session, user: User, today: date) -> dict:
    month = today.replace(day=1)
    next_month, previous = add_months(month, 1), add_months(month, -1)
    since = add_months(month, 1 - FLOW_MONTHS)

    mine = Expense.user_id == user.id
    spent = _by_month(db, Expense, previous, mine, Expense.date < next_month)
    incomes = _by_month(db, Income, since, Income.user_id == user.id)
    pix = _by_month(db, Expense, since, mine, Expense.card_id.is_(None))
    paid = _by_month(db, InvoicePayment, since, InvoicePayment.payer_id == user.id)
    keys = [f"{add_months(since, n):%Y-%m}" for n in range(FLOW_MONTHS)]
    flow = [
        {"month": k, "in_cents": incomes.get(k, 0), "out_cents": pix.get(k, 0) + paid.get(k, 0)} for k in keys
    ]

    amount = func.sum(Expense.amount_cents)
    categories = db.execute(
        select(Expense.category, amount)
        .where(mine, Expense.date >= month, Expense.date < next_month)
        .group_by(Expense.category)
        .order_by(amount.desc(), Expense.category)
    )
    by_category = [{"category": category, "amount_cents": int(cents)} for category, cents in categories]

    cards = db.scalars(
        select(Card).where(Card.user_id == user.id, Card.archived.is_(False)).order_by(Card.id)
    ).all()
    invoices = invoices_by_card(db, cards)
    card_rows = [
        {
            "card": card,
            "debt_cents": sum(i.remaining_cents for i in invoices[card.id]),
            "next_invoice": invoices[card.id][0] if invoices[card.id] else None,
        }
        for card in cards
    ]
    upcoming = [
        {"card_id": card_id, "due_date": i.due_date, "remaining_cents": i.remaining_cents}
        for card_id, items in invoices.items()
        for i in items
    ]
    upcoming.sort(key=lambda row: (row["due_date"], row["card_id"]))

    open_cents = sum(row["debt_cents"] for row in card_rows)
    available_cents = available(db, user)
    return {
        "month": f"{month:%Y-%m}",
        "spent_cents": spent.get(f"{month:%Y-%m}", 0),
        "previous_spent_cents": spent.get(f"{previous:%Y-%m}", 0),
        "available_cents": available_cents,
        "open_invoices_cents": open_cents,
        "total_cents": available_cents - open_cents,
        "saved_cents": flow[-1]["in_cents"] - flow[-1]["out_cents"],
        "cards": card_rows,
        "flow": flow,
        "by_category": by_category,
        "upcoming": upcoming,
    }
