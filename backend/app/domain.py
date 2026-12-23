"""Regras puras de datas e valores, sem banco de dados."""

import unicodedata
from calendar import monthrange
from datetime import date


def day_in_month(year: int, month: int, day: int) -> date:
    return date(year, month, min(day, monthrange(year, month)[1]))


def add_months(d: date, n: int) -> date:
    index = d.year * 12 + d.month - 1 + n
    return day_in_month(index // 12, index % 12 + 1, d.day)


def split_installments(total_cents: int, count: int) -> list[int]:
    base, extra = divmod(total_cents, count)
    return [base + 1] * extra + [base] * (count - extra)


def closing_date_for(purchase: date, closing_day: int) -> date:
    closing = day_in_month(purchase.year, purchase.month, closing_day)
    if purchase <= closing:
        return closing
    following = add_months(purchase.replace(day=1), 1)
    return day_in_month(following.year, following.month, closing_day)


def due_date_for(closing: date, due_day: int) -> date:
    due = day_in_month(closing.year, closing.month, due_day)
    if due > closing:
        return due
    following = add_months(closing.replace(day=1), 1)
    return day_in_month(following.year, following.month, due_day)


def allocate_payments(invoices: dict[date, int], paid_cents: int) -> dict[date, int]:
    """Devolve quanto falta em cada fatura, quitando primeiro as mais antigas."""
    remaining = {}
    for closing in sorted(invoices):
        used = min(paid_cents, invoices[closing])
        remaining[closing] = invoices[closing] - used
        paid_cents -= used
    return remaining


def normalize_name(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(c for c in decomposed if not unicodedata.combining(c)).split())
