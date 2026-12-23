import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.db import Base, get_db, make_engine
from app.main import create_app


@pytest.fixture
def session_factory():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def db(session_factory):
    with session_factory() as session:
        yield session


@pytest.fixture
def app(session_factory):
    application = create_app()

    def override():
        with session_factory() as session:
            yield session

    application.dependency_overrides[get_db] = override
    return application


@pytest.fixture
def make_client(app):
    return lambda: TestClient(app)


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture(autouse=True)
def fast_password_hash(monkeypatch):
    from argon2 import PasswordHasher

    from app import security

    monkeypatch.setattr(security, "hasher", PasswordHasher(time_cost=1, memory_cost=8, parallelism=1))


@pytest.fixture
def make_user(make_client):
    def create(username="joao"):
        new_client = make_client()
        response = new_client.post(
            "/api/auth/register",
            json={"username": username, "display_name": username.title(), "password": "senha-forte"},
        )
        assert response.status_code == 201, response.text
        return new_client

    return create


@pytest.fixture
def auth_client(make_user):
    return make_user()


CARD = {"bank_slug": "inter", "nickname": "Inter do dia a dia", "tier": "standard", "closing_day": 10, "due_day": 17}


@pytest.fixture
def card(auth_client):
    response = auth_client.post("/api/cards", json=CARD)
    assert response.status_code == 201, response.text
    return response.json()
