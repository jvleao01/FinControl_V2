from datetime import date, timedelta

import pytest

from app.clock import today
from app.ledger import available, card_debt, open_invoices
from app.models import Card, Expense, User
from tests.test_expenses import spend
from tests.test_incomes import SALARY

TODAY = today()


def pay(client, card, cents, when=TODAY):
    return client.post(f"/api/cards/{card['id']}/payments", json={"amount_cents": cents, "date": when.isoformat()})


def debt(db, card):
    return card_debt(db, card["id"])


@pytest.fixture
def user(auth_client, db):
    return db.get(User, 1)


def test_acceptance_example(auth_client, db, user, card):
    auth_client.post("/api/incomes", json=SALARY)
    spend(auth_client, amount_cents=80000)
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    assert (available(db, user), debt(db, card)) == (220000, 50000)
    assert pay(auth_client, card, 50000).status_code == 201
    assert (available(db, user), debt(db, card)) == (170000, 0)


def test_opening_balance_counts(auth_client, db):
    auth_client.patch("/api/profile", json={"opening_balance_cents": 700})
    assert available(db, db.get(User, 1)) == 700


def test_partial_advance_and_undo(auth_client, db, card):
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    payment = pay(auth_client, card, 20000).json()
    assert debt(db, card) == 30000
    listed = auth_client.get(f"/api/cards/{card['id']}/payments").json()
    assert [(p["amount_cents"], p["payer_name"], p["mine"]) for p in listed] == [(20000, "Joao", True)]
    assert auth_client.delete(f"/api/payments/{payment['id']}").status_code == 204
    assert debt(db, card) == 50000


def test_payment_above_debt_rejected(auth_client, db, card):
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    assert pay(auth_client, card, 50001).status_code == 409
    assert debt(db, card) == 50000


def test_cannot_shrink_paid_expense(auth_client, db, card):
    expense = spend(auth_client, amount_cents=50000, card_id=card["id"])[0]
    pay(auth_client, card, 50000)
    url = f"/api/expenses/{expense['id']}"
    for response in (
        auth_client.delete(url),
        auth_client.patch(url, json={"amount_cents": 49999}),
        auth_client.patch(url, json={"card_id": None}),
    ):
        assert response.status_code == 409
        assert "Remova o pagamento" in response.json()["detail"]
    assert debt(db, card) == 0
    assert auth_client.patch(url, json={"amount_cents": 60000}).status_code == 200


def test_card_with_debt_cannot_be_deleted(auth_client, card):
    expense = spend(auth_client, amount_cents=50000, card_id=card["id"])[0]
    url = f"/api/cards/{card['id']}"
    assert auth_client.delete(url).status_code == 409
    payment = pay(auth_client, card, 50000).json()
    assert auth_client.delete(url).status_code == 204
    # Nada pode criar divida escondida em cartao excluido.
    assert auth_client.delete(f"/api/payments/{payment['id']}").status_code == 409
    assert auth_client.patch(f"/api/expenses/{expense['id']}", json={"amount_cents": 60000}).status_code == 409


def test_future_payment_rejected(auth_client, card):
    spend(auth_client, card_id=card["id"])
    assert pay(auth_client, card, 100, TODAY + timedelta(days=1)).status_code == 422


def test_only_payer_deletes_payment(make_user, auth_client, card):
    spend(auth_client, card_id=card["id"])
    payment = pay(auth_client, card, 100).json()
    assert make_user("bia").delete(f"/api/payments/{payment['id']}").status_code == 404


def test_invoices_grouped_by_closing_date(auth_client, db, card):
    def add(when, cents, group, number=1, count=1):
        db.add(
            Expense(
                user_id=1, card_id=card["id"], description="x", category="outros", amount_cents=cents,
                date=when, group_id=group, installment_number=number, installment_count=count,
            )
        )

    add(date(2026, 1, 10), 100, "a")
    add(date(2026, 1, 11), 200, "b")
    db.commit()
    invoices = open_invoices(db, db.get(Card, card["id"]))
    assert [(i.closing_date, i.due_date, i.remaining_cents) for i in invoices] == [
        (date(2026, 1, 10), date(2026, 1, 17), 100),
        (date(2026, 2, 10), date(2026, 2, 17), 200),
    ]


def test_end_of_month_installments_never_share_an_invoice(auth_client, db, card):
    db.get(Card, card["id"]).closing_day = 30
    for n, when in enumerate([date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31)], 1):
        db.add(
            Expense(
                user_id=1, card_id=card["id"], description="x", category="outros", amount_cents=100,
                date=when, group_id="g", installment_number=n, installment_count=3,
            )
        )
    db.commit()
    invoices = open_invoices(db, db.get(Card, card["id"]))
    assert [i.closing_date for i in invoices] == [date(2026, 2, 28), date(2026, 3, 30), date(2026, 4, 30)]


def test_paid_invoice_protected_even_with_newer_debt(auth_client, db, card):
    from app.domain import add_months

    old = spend(auth_client, amount_cents=20000, card_id=card["id"], date=add_months(TODAY, -3).isoformat())[0]
    pay(auth_client, card, 20000)
    new = spend(auth_client, amount_cents=30000, card_id=card["id"])[0]
    url = f"/api/expenses/{old['id']}"
    assert auth_client.patch(url, json={"amount_cents": 19999}).status_code == 409
    assert auth_client.patch(url, json={"date": TODAY.isoformat()}).status_code == 409
    assert auth_client.delete(url).status_code == 409
    assert debt(db, card) == 30000
    # A fatura nova, sem pagamento, continua livre.
    assert auth_client.patch(f"/api/expenses/{new['id']}", json={"amount_cents": 10}).status_code == 200
    assert auth_client.delete(f"/api/expenses/{new['id']}").status_code == 204


def test_unpaid_part_of_invoice_can_shrink(auth_client, db, card):
    expense = spend(auth_client, amount_cents=50000, card_id=card["id"])[0]
    pay(auth_client, card, 20000)
    url = f"/api/expenses/{expense['id']}"
    assert auth_client.patch(url, json={"amount_cents": 20000}).status_code == 200
    assert auth_client.patch(url, json={"amount_cents": 19999}).status_code == 409


def test_blocked_edit_explains_partner_payment(auth_client, card):
    expense = spend(auth_client, amount_cents=500, card_id=card["id"])[0]
    pay(auth_client, card, 500)
    detail = auth_client.delete(f"/api/expenses/{expense['id']}").json()["detail"]
    assert "só o parceiro pode remover" in detail
