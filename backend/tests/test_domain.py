from datetime import UTC, date, datetime

import pytest

from app.clock import today
from app.domain import (
    add_months,
    allocate_payments,
    closing_date_for,
    due_date_for,
    normalize_name,
    split_installments,
)


def test_today_uses_sao_paulo():
    assert today(datetime(2027, 1, 1, 1, 0, tzinfo=UTC)) == date(2026, 12, 31)


def test_add_months_clamps():
    assert add_months(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert add_months(date(2026, 12, 15), 1) == date(2027, 1, 15)
    assert add_months(date(2026, 1, 15), -1) == date(2025, 12, 15)


@pytest.mark.parametrize(
    ("total", "count", "parts"), [(10000, 3, [3334, 3333, 3333]), (101, 3, [34, 34, 33]), (500, 1, [500])]
)
def test_split_keeps_total(total, count, parts):
    assert split_installments(total, count) == parts


def test_closing_date():
    assert closing_date_for(date(2026, 12, 10), 10) == date(2026, 12, 10)
    assert closing_date_for(date(2026, 12, 11), 10) == date(2027, 1, 10)
    assert closing_date_for(date(2027, 2, 28), 31) == date(2027, 2, 28)
    assert closing_date_for(date(2027, 1, 31), 30) == date(2027, 2, 28)


def test_due_date_is_first_after_closing():
    assert due_date_for(date(2026, 12, 10), 17) == date(2026, 12, 17)
    assert due_date_for(date(2026, 12, 28), 5) == date(2027, 1, 5)
    assert due_date_for(date(2026, 12, 10), 10) == date(2027, 1, 10)


def test_payments_cover_oldest_first():
    a, b = date(2026, 12, 10), date(2027, 1, 10)
    assert allocate_payments({b: 3000, a: 5000}, 6000) == {a: 0, b: 2000}


def test_normalize():
    assert normalize_name("  Pão   de AÇÚCAR ") == "pao de acucar"
