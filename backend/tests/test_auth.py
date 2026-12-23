import pytest

ANA = {"username": "ana", "display_name": "Ana", "password": "senha-forte"}


def test_register_sets_httponly_cookie(client):
    response = client.post("/api/auth/register", json=ANA)
    assert response.status_code == 201
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "samesite=lax" in cookie.lower()
    assert "password" not in response.text
    assert client.get("/api/auth/me").json() == {
        "id": 1,
        "username": "ana",
        "display_name": "Ana",
        "theme": "dark",
        "opening_balance_cents": 0,
        "has_avatar": False,
    }


def test_me_requires_session(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"] == "Entre na sua conta para continuar."


def test_username_is_case_insensitive(client):
    assert client.post("/api/auth/register", json=ANA | {"username": "Joao"}).status_code == 201
    assert client.post("/api/auth/register", json=ANA | {"username": "joao"}).status_code == 409
    login = client.post("/api/auth/login", json={"username": "JOAO", "password": ANA["password"]})
    assert login.status_code == 200


@pytest.mark.parametrize(("password", "status"), [("1234567", 422), ("12345678", 201)])
def test_password_length(client, password, status):
    response = client.post("/api/auth/register", json=ANA | {"password": password})
    assert response.status_code == status


def test_validation_message_is_portuguese_text(client):
    response = client.post("/api/auth/register", json=ANA | {"password": "curta"})
    assert response.json()["detail"] == "Confira o campo senha: use pelo menos 8 caracteres."


def test_wrong_user_and_wrong_password_same_response(make_user, client):
    make_user("ana")
    unknown = client.post("/api/auth/login", json={"username": "ninguem", "password": "senha-forte"})
    wrong = client.post("/api/auth/login", json={"username": "ana", "password": "senha-errada"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_sixth_failed_login_blocked(make_user, client):
    make_user("ana")
    body = {"username": "ana", "password": "senha-errada"}
    assert [client.post("/api/auth/login", json=body).status_code for _ in range(6)] == [401] * 5 + [429]


def test_successful_login_clears_failures(make_user, client):
    make_user("ana")
    wrong = {"username": "ana", "password": "senha-errada"}
    right = {"username": "ana", "password": "senha-forte"}
    for _ in range(2):
        for _ in range(4):
            client.post("/api/auth/login", json=wrong)
        assert client.post("/api/auth/login", json=right).status_code == 200


def test_logout_invalidates_token(auth_client, make_client):
    token = auth_client.cookies["fincontrol_session"]
    assert auth_client.post("/api/auth/logout").status_code == 204
    thief = make_client()
    thief.cookies.set("fincontrol_session", token)
    assert thief.get("/api/auth/me").status_code == 401


def test_expired_session_rejected(auth_client, db):
    from datetime import timedelta

    from app.models import UserSession, utcnow

    db.query(UserSession).update({"expires_at": utcnow() - timedelta(seconds=1)})
    db.commit()
    assert auth_client.get("/api/auth/me").status_code == 401


def test_foreign_origin_rejected(auth_client):
    foreign = auth_client.post("/api/auth/logout", headers={"Origin": "https://evil.example"})
    assert foreign.status_code == 403
    same = auth_client.post("/api/auth/logout", headers={"Origin": "http://testserver"})
    assert same.status_code == 204
