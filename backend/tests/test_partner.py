from datetime import timedelta

import pytest

from app.ledger import available, card_debt
from app.models import PartnerInvite, User, utcnow
from tests.conftest import CARD
from tests.test_cards import create_bank
from tests.test_expenses import spend
from tests.test_payments import pay
from tests.test_profile import png

VIEW = {"view": "partner"}


def link(a, b):
    code = a.post("/api/partner/invite").json()["code"]
    response = b.post("/api/partner/accept", json={"code": code.lower()})
    assert response.status_code == 200, response.text
    return code


@pytest.fixture
def couple(make_user):
    ana, bia = make_user("ana"), make_user("bia")
    link(ana, bia)
    return ana, bia


def test_invite_links_both(couple):
    ana, bia = couple
    assert ana.get("/api/partner").json()["partner"]["display_name"] == "Bia"
    assert bia.get("/api/partner").json()["partner"]["display_name"] == "Ana"


def test_invite_expiry_has_timezone(auth_client):
    assert auth_client.post("/api/partner/invite").json()["expires_at"].endswith(("Z", "+00:00"))


def test_without_partner(auth_client):
    assert auth_client.get("/api/partner").json() == {"partner": None}
    assert auth_client.get("/api/expenses", params=VIEW).status_code == 403
    assert auth_client.get("/api/partner/avatar").status_code == 404


def test_invalid_codes_rejected(make_user, db):
    ana, bia = make_user("ana"), make_user("bia")
    used = link(ana, bia)
    bia.delete("/api/partner")
    assert bia.post("/api/partner/accept", json={"code": used}).status_code == 404
    fresh = ana.post("/api/partner/invite").json()["code"]
    assert ana.post("/api/partner/accept", json={"code": fresh}).status_code == 409
    db.query(PartnerInvite).update({"expires_at": utcnow() - timedelta(seconds=1)})
    db.commit()
    assert bia.post("/api/partner/accept", json={"code": fresh}).status_code == 404


def test_only_one_partner(couple, make_user):
    ana, bia = couple
    carla = make_user("carla")
    code = carla.post("/api/partner/invite").json()["code"]
    assert ana.post("/api/partner/accept", json={"code": code}).status_code == 409
    assert ana.post("/api/partner/invite").status_code == 409


def test_old_invite_useless_after_linking(make_user):
    ana, bia, carla = make_user("ana"), make_user("bia"), make_user("carla")
    old = ana.post("/api/partner/invite").json()["code"]
    link(bia, ana)
    assert carla.post("/api/partner/accept", json={"code": old}).status_code == 404


def test_partner_reads_but_cannot_edit(couple):
    ana, bia = couple
    bank = create_bank(ana).json()
    card = ana.post("/api/cards", json=CARD | {"bank_slug": None, "custom_bank_id": bank["custom_bank_id"]}).json()
    expense = spend(ana, card_id=card["id"])[0]
    ana.put("/api/profile/avatar", files={"file": ("a.png", png(), "image/png")})
    assert [e["id"] for e in bia.get("/api/expenses", params=VIEW).json()["items"]] == [expense["id"]]
    assert bia.get("/api/expenses").json()["items"] == []
    assert [c["id"] for c in bia.get("/api/cards", params=VIEW).json()] == [card["id"]]
    assert bia.get("/api/incomes", params=VIEW).status_code == 200
    assert bia.get(bank["logo_url"]).status_code == 200
    assert bia.get("/api/partner/avatar").status_code == 200
    assert bia.patch(f"/api/expenses/{expense['id']}", json={"amount_cents": 1}).status_code == 404
    assert bia.delete(f"/api/cards/{card['id']}").status_code == 404


def test_partner_pays_my_invoice(couple, db):
    ana, bia = couple
    card = ana.post("/api/cards", json=CARD).json()
    spend(ana, amount_cents=5000, card_id=card["id"])
    assert pay(bia, card, 2000).status_code == 201
    assert card_debt(db, card["id"]) == 3000
    assert (available(db, db.get(User, 1)), available(db, db.get(User, 2))) == (0, -2000)
    payment = ana.get(f"/api/cards/{card['id']}/payments").json()[0]
    assert (payment["payer_name"], payment["mine"]) == ("Bia", False)


def test_unlink_ends_access_keeps_payment(couple, db):
    ana, bia = couple
    card = ana.post("/api/cards", json=CARD).json()
    spend(ana, amount_cents=5000, card_id=card["id"])
    payment = pay(bia, card, 2000).json()
    assert ana.delete("/api/partner").status_code == 204
    assert bia.get("/api/expenses", params=VIEW).status_code == 403
    assert bia.get(f"/api/cards/{card['id']}/payments").status_code == 404
    assert pay(bia, card, 100).status_code == 404
    assert bia.delete(f"/api/payments/{payment['id']}").status_code == 409
    assert card_debt(db, card["id"]) == 3000


def test_can_link_again_after_unlink(couple):
    ana, bia = couple
    ana.delete("/api/partner")
    link(bia, ana)
    assert ana.get("/api/partner").json()["partner"]["display_name"] == "Bia"
