from app.clock import today
from app.domain import add_months
from tests.conftest import CARD
from tests.test_expenses import spend
from tests.test_incomes import SALARY
from tests.test_partner import link
from tests.test_payments import pay

TODAY = today()


def dashboard(client, **params):
    response = client.get("/api/dashboard", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def numbers(data):
    return data["spent_cents"], data["available_cents"], data["total_cents"]


def test_dashboard_acceptance(auth_client, card):
    auth_client.post("/api/incomes", json=SALARY)
    spend(auth_client, amount_cents=80000)
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    before = dashboard(auth_client)
    assert numbers(before) == (130000, 220000, 170000)
    assert before["open_invoices_cents"] == before["cards"][0]["debt_cents"] == 50000
    assert before["cards"][0]["card"]["bank"]["name"] == "Inter"
    assert before["upcoming"][0]["remaining_cents"] == 50000
    pay(auth_client, card, 50000)
    after = dashboard(auth_client)
    assert numbers(after) == (130000, 170000, 170000)
    assert after["cards"][0]["next_invoice"] is None
    assert after["upcoming"] == []
    assert after["saved_cents"] == 300000 - 80000 - 50000


def test_empty_account(auth_client):
    data = dashboard(auth_client)
    assert numbers(data) == (0, 0, 0)
    assert data["cards"] == data["by_category"] == data["upcoming"] == []
    months = [add_months(TODAY.replace(day=1), n).strftime("%Y-%m") for n in range(-5, 1)]
    assert data["flow"] == [{"month": m, "in_cents": 0, "out_cents": 0} for m in months]


def test_debt_gives_negative_total(auth_client, card):
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    assert dashboard(auth_client)["total_cents"] == -50000


def test_flow_does_not_double_count_card(auth_client, card):
    spend(auth_client, amount_cents=50000, card_id=card["id"])
    assert dashboard(auth_client)["flow"][-1]["out_cents"] == 0
    pay(auth_client, card, 50000)
    assert dashboard(auth_client)["flow"][-1]["out_cents"] == 50000


def test_previous_month_and_categories(auth_client):
    spend(auth_client, amount_cents=700, date=add_months(TODAY, -1).isoformat())
    spend(auth_client, amount_cents=100)
    spend(auth_client, amount_cents=300, description="Padaria", category="mercado")
    data = dashboard(auth_client)
    assert (data["spent_cents"], data["previous_spent_cents"]) == (400, 700)
    assert data["by_category"] == [
        {"category": "mercado", "amount_cents": 300},
        {"category": "transporte", "amount_cents": 100},
    ]
    assert data["flow"][-2]["out_cents"] == 700


def test_installments_all_owed_but_spent_monthly(auth_client, card):
    spend(auth_client, amount_cents=30000, card_id=card["id"], installments=3)
    data = dashboard(auth_client)
    assert (data["spent_cents"], data["open_invoices_cents"], len(data["upcoming"])) == (10000, 30000, 3)
    assert data["cards"][0]["next_invoice"]["remaining_cents"] == 10000


def test_partner_view(make_user):
    ana, bia = make_user("ana"), make_user("bia")
    ana.post("/api/cards", json=CARD)
    spend(ana, amount_cents=900)
    assert bia.get("/api/dashboard", params={"view": "partner"}).status_code == 403
    link(ana, bia)
    assert dashboard(bia, view="partner")["spent_cents"] == 900
    assert dashboard(bia)["spent_cents"] == 0
