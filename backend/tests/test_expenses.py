from datetime import timedelta

import pytest

from app.clock import today
from app.domain import add_months
from tests.conftest import CARD

TODAY = today()


def body(**changes):
    return {
        "description": "Uber",
        "amount_cents": 2500,
        "date": TODAY.isoformat(),
        "card_id": None,
        "category": "transporte",
    } | changes


def spend(client, **changes):
    response = client.post("/api/expenses", json=body(**changes))
    assert response.status_code == 201, response.text
    return response.json()


def test_uber_becomes_transport_forever(auth_client):
    spend(auth_client)
    assert spend(auth_client, description="  UBER ", category="lazer")[0]["category"] == "transporte"
    assert spend(auth_client, description="uber", category=None)[0]["category"] == "transporte"
    match = auth_client.get("/api/category-rules/match", params={"name": "ÜBER"})
    assert match.json() == {"category": "transporte"}


def test_unknown_name_requires_category(auth_client):
    response = auth_client.post("/api/expenses", json=body(category=None))
    assert response.status_code == 422
    assert "tipo de gasto" in response.json()["detail"]


def test_unknown_category_rejected(auth_client):
    assert auth_client.post("/api/expenses", json=body(category="foguetes")).status_code == 422


def test_rule_edit_affects_only_next(auth_client):
    old = spend(auth_client)[0]
    rule = auth_client.get("/api/category-rules").json()[0]
    assert auth_client.patch(f"/api/category-rules/{rule['id']}", json={"category": "lazer"}).status_code == 200
    new = spend(auth_client)[0]
    categories = {e["id"]: e["category"] for e in auth_client.get("/api/expenses").json()["items"]}
    assert categories == {old["id"]: "transporte", new["id"]: "lazer"}


def test_rules_are_per_user(make_user):
    ana, bia = make_user("ana"), make_user("bia")
    spend(ana)
    rule = ana.get("/api/category-rules").json()[0]
    assert bia.get("/api/category-rules/match", params={"name": "uber"}).json() == {"category": None}
    assert bia.patch(f"/api/category-rules/{rule['id']}", json={"category": "lazer"}).status_code == 404


def test_installments(auth_client, card):
    items = spend(auth_client, amount_cents=10000, card_id=card["id"], installments=3)
    assert [i["amount_cents"] for i in items] == [3334, 3333, 3333]
    assert [i["date"] for i in items] == [add_months(TODAY, n).isoformat() for n in range(3)]
    assert [i["installment_number"] for i in items] == [1, 2, 3]


def test_delete_installment_removes_purchase(auth_client, card):
    items = spend(auth_client, amount_cents=10000, card_id=card["id"], installments=3)
    assert auth_client.delete(f"/api/expenses/{items[1]['id']}").status_code == 204
    assert auth_client.get("/api/expenses").json()["total_count"] == 0


def test_edit_installment_updates_group_only_text(auth_client, card):
    items = spend(auth_client, amount_cents=9000, card_id=card["id"], installments=3)
    url = f"/api/expenses/{items[1]['id']}"
    assert auth_client.patch(url, json={"description": "Geladeira", "category": "casa"}).status_code == 422
    assert auth_client.patch(url, json={"description": "Geladeira", "category": "compras"}).status_code == 200
    listed = auth_client.get("/api/expenses").json()["items"]
    assert {(i["description"], i["category"]) for i in listed} == {("Geladeira", "compras")}
    assert auth_client.patch(url, json={"amount_cents": 1}).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"installments": 2},
        {"date": (TODAY + timedelta(days=1)).isoformat()},
        {"amount_cents": 0},
        {"amount_cents": 10.5},
        {"amount_cents": 3_000_000_000},
        {"description": "   "},
    ],
)
def test_invalid_expense_rejected(auth_client, change):
    assert auth_client.post("/api/expenses", json=body(**change)).status_code == 422


def test_more_installments_than_cents_rejected(auth_client, card):
    response = auth_client.post("/api/expenses", json=body(amount_cents=2, installments=3, card_id=card["id"]))
    assert response.status_code == 422


def test_other_users_data_is_404(make_user):
    ana, bia = make_user("ana"), make_user("bia")
    card = ana.post("/api/cards", json=CARD).json()
    expense = spend(ana)[0]
    assert bia.post("/api/expenses", json=body(card_id=card["id"])).status_code == 404
    assert bia.patch(f"/api/expenses/{expense['id']}", json={"amount_cents": 1}).status_code == 404
    assert bia.delete(f"/api/expenses/{expense['id']}").status_code == 404
    assert bia.get("/api/expenses").json() == {"items": [], "total_count": 0, "total_cents": 0}


def test_edit_expense(auth_client, card):
    expense = spend(auth_client)[0]
    url = f"/api/expenses/{expense['id']}"
    edited = auth_client.patch(url, json={"amount_cents": 900, "card_id": card["id"]}).json()
    assert (edited["amount_cents"], edited["card"]["id"]) == (900, card["id"])
    assert auth_client.patch(url, json={"card_id": None}).json()["card"] is None
    future = (TODAY + timedelta(days=1)).isoformat()
    assert auth_client.patch(url, json={"date": future}).status_code == 422


def test_filters_and_total(auth_client, card):
    last_month = add_months(TODAY, -1).isoformat()
    spend(auth_client, amount_cents=100)
    spend(auth_client, amount_cents=200, description="Uber", card_id=card["id"])
    spend(auth_client, amount_cents=400, description="Padaria 100%", category="mercado")
    spend(auth_client, amount_cents=800, date=last_month)

    def total(**params):
        return auth_client.get("/api/expenses", params=params).json()["total_cents"]

    month = TODAY.strftime("%Y-%m")
    assert total() == 1500
    assert total(month=month) == 700
    assert total(month=month, pix=True) == 500
    assert total(card_id=card["id"]) == 200
    assert total(category="mercado") == 400
    assert total(search="100%") == 400
    assert auth_client.get("/api/expenses", params={"month": "2026-13"}).status_code == 422


def test_pagination_newest_first(auth_client):
    for n in range(52):
        spend(auth_client, amount_cents=n + 1)
    first = auth_client.get("/api/expenses").json()
    second = auth_client.get("/api/expenses", params={"page": 2}).json()
    assert (len(first["items"]), len(second["items"]), first["total_count"]) == (50, 2, 52)
    assert first["items"][0]["amount_cents"] == 52


def test_editing_old_expense_keeps_its_category(auth_client):
    old = spend(auth_client)[0]
    rule = auth_client.get("/api/category-rules").json()[0]
    auth_client.patch(f"/api/category-rules/{rule['id']}", json={"category": "lazer"})
    body = {"description": "UBER", "category": "lazer", "amount_cents": 1}
    edited = auth_client.patch(f"/api/expenses/{old['id']}", json=body).json()
    assert (edited["category"], edited["description"], edited["amount_cents"]) == ("transporte", "UBER", 1)
