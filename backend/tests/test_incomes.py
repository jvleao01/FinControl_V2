from datetime import timedelta

import pytest

from app.clock import today

TODAY = today()
SALARY = {"kind": "salary", "description": "Salário", "amount_cents": 300000, "date": TODAY.isoformat()}


def test_create_list_edit_delete(auth_client):
    income = auth_client.post("/api/incomes", json=SALARY)
    assert income.status_code == 201
    url = f"/api/incomes/{income.json()['id']}"
    assert auth_client.patch(url, json={"kind": "transfer", "amount_cents": 100}).json()["kind"] == "transfer"
    page = auth_client.get("/api/incomes", params={"month": TODAY.strftime("%Y-%m")}).json()
    assert (page["total_count"], page["total_cents"]) == (1, 100)
    assert auth_client.delete(url).status_code == 204
    assert auth_client.get("/api/incomes").json()["items"] == []


@pytest.mark.parametrize(
    "change",
    [{"date": (TODAY + timedelta(days=1)).isoformat()}, {"kind": "loteria"}, {"amount_cents": -5}],
)
def test_invalid_income_rejected(auth_client, change):
    assert auth_client.post("/api/incomes", json=SALARY | change).status_code == 422


def test_other_user_gets_404(make_user):
    ana, bia = make_user("ana"), make_user("bia")
    url = f"/api/incomes/{ana.post('/api/incomes', json=SALARY).json()['id']}"
    assert bia.patch(url, json={"amount_cents": 1}).status_code == 404
    assert bia.delete(url).status_code == 404
