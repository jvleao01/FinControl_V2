from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext

from app import models  # noqa: F401
from app.config import normalize_db_url
from app.db import Base, make_engine

BACKEND = Path(__file__).resolve().parents[1]


def test_neon_url_uses_psycopg():
    expected = "postgresql+psycopg://u:p@h/db?sslmode=require"
    assert normalize_db_url("postgresql://u:p@h/db?sslmode=require") == expected
    assert normalize_db_url("postgres://u:p@h/db?sslmode=require") == expected


def test_migration_matches_models(tmp_path):
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["url"] = url
    command.upgrade(config, "head")
    engine = make_engine(url)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert diff == []
