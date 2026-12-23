import pytest

from tests.conftest import CARD
from tests.test_profile import png


def create_bank(client, color="#123456", name="Banco da Vila"):
    return client.post("/api/banks", data={"name": name, "color": color}, files={"logo": ("l.png", png(), "image/png")})


def test_create_black_card(auth_client):
    response = auth_client.post("/api/cards", json=CARD | {"tier": "black"})
    assert response.status_code == 201
    body = response.json()
    assert body["tier"] == "black"
    assert body["bank"]["name"] == "Inter"
    assert body["bank"]["color"].startswith("#")
    assert auth_client.get("/api/cards").json() == [body]


@pytest.mark.parametrize(
    "change",
    [{"tier": "gold"}, {"closing_day": 32}, {"due_day": 0}, {"bank_slug": "nao-existe"}, {"bank_slug": None}],
)
def test_invalid_card_rejected(auth_client, change):
    assert auth_client.post("/api/cards", json=CARD | change).status_code == 422


def test_custom_bank_with_logo(auth_client):
    bank = create_bank(auth_client).json()
    body = CARD | {"bank_slug": None, "custom_bank_id": bank["custom_bank_id"]}
    card = auth_client.post("/api/cards", json=body).json()
    assert (card["bank"]["name"], card["bank"]["color"]) == ("Banco da Vila", "#123456")
    logo = auth_client.get(card["bank"]["logo_url"])
    assert logo.headers["content-type"] == "image/webp"
    assert "Banco da Vila" in [b["name"] for b in auth_client.get("/api/banks").json()]


def test_custom_bank_bad_color_rejected(auth_client):
    assert create_bank(auth_client, color="red").status_code == 422


def test_no_card_limit(auth_client):
    for n in range(30):
        assert auth_client.post("/api/cards", json=CARD | {"nickname": f"Cartão {n}"}).status_code == 201
    assert len(auth_client.get("/api/cards").json()) == 30


def test_edit_and_archive(auth_client, card):
    url = f"/api/cards/{card['id']}"
    assert auth_client.patch(url, json={"tier": "black", "due_day": 20}).json()["tier"] == "black"
    assert auth_client.delete(url).status_code == 204
    assert auth_client.get("/api/cards").json() == []
    assert auth_client.patch(url, json={"tier": "standard"}).status_code == 404


def test_other_user_gets_404(make_user):
    owner, other = make_user("ana"), make_user("bia")
    bank = create_bank(owner).json()
    card = owner.post("/api/cards", json=CARD).json()
    assert other.get(bank["logo_url"]).status_code == 404
    assert other.patch(f"/api/cards/{card['id']}", json={"tier": "black"}).status_code == 404
    assert other.delete(f"/api/cards/{card['id']}").status_code == 404
    stolen = CARD | {"bank_slug": None, "custom_bank_id": bank["custom_bank_id"]}
    assert other.post("/api/cards", json=stolen).status_code == 404


def test_categories(auth_client):
    categories = auth_client.get("/api/categories").json()
    assert {"slug": "transporte", "name": "Transporte"} in categories
    assert len(categories) == 10


def test_every_builtin_bank_ships_its_logo():
    from pathlib import Path

    from app.catalog import BANKS

    public = Path(__file__).resolve().parents[2] / "frontend" / "public"
    assert [b.slug for b in BANKS.values() if not (public / b.logo_url.lstrip("/")).is_file()] == []


def test_white_logo_is_marked(auth_client):
    banks = {b["slug"]: b["logo_on_color"] for b in auth_client.get("/api/banks").json()}
    assert banks["neon"] is True and banks["inter"] is False
