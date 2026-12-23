from typing import Annotated

from pydantic import Field

# Cabe no INTEGER de 32 bits do PostgreSQL: R$ 20 milhoes por lancamento.
MAX_CENTS = 2_000_000_000

PositiveCents = Annotated[int, Field(gt=0, le=MAX_CENTS)]
