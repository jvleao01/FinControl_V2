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
