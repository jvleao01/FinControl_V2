"""Tipos de campo compartilhados pelas rotas de lancamentos."""

from datetime import date
from typing import Annotated

from fastapi import Depends, HTTPException
from pydantic import AfterValidator, StringConstraints

from app.catalog import CATEGORIES
from app.clock import today
from app.domain import add_months


def _not_future(value: date) -> date:
    if value > today():
        raise ValueError("não pode ser uma data futura.")
    if value.year < 2000:
        raise ValueError("use uma data a partir de 2000.")
    return value


def _known_category(value: str) -> str:
    if value not in CATEGORIES:
        raise ValueError("escolha um tipo da lista.")
    return value


PastDate = Annotated[date, AfterValidator(_not_future)]
Category = Annotated[str, AfterValidator(_known_category)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


def month_range(month: str | None = None) -> tuple[date, date] | None:
    """Converte ?month=YYYY-MM em [inicio, inicio do mes seguinte)."""
    if not month:
        return None
    try:
        year, number = month.split("-")
        start = date(int(year), int(number), 1)
        return start, add_months(start, 1)
    except ValueError:
        raise HTTPException(422, "Mês inválido. Use o formato AAAA-MM.") from None


MonthRange = Annotated[tuple[date, date] | None, Depends(month_range)]
