from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("America/Sao_Paulo")


def today(now: datetime | None = None) -> date:
    """O servidor roda em UTC; o dia que vale e o de Sao Paulo."""
    return (now or datetime.now(UTC)).astimezone(TIMEZONE).date()
