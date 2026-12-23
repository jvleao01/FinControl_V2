from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_db_url(url: str) -> str:
    """O Neon entrega postgresql:// ou postgres://; o driver usado e o psycopg 3."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str = "sqlite:///./fincontrol.db"
    cookie_secure: bool = False
    allowed_origins: list[str] = []
    # O Render define RENDER=true em todos os servicos.
    render: bool = False

    @model_validator(mode="after")
    def require_real_database(self) -> "Settings":
        if self.render and self.database_url.startswith("sqlite"):
            raise ValueError("Defina DATABASE_URL com o banco do Neon: o disco do Render é apagado a cada reinício.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
