from alembic import context

from app import models  # noqa: F401
from app.config import get_settings
from app.db import Base, make_engine

url = context.config.attributes.get("url") or get_settings().database_url
engine = make_engine(url)
with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=connection.dialect.name == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
