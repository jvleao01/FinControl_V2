from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

FIELDS = {
    "username": "usuário",
    "display_name": "nome",
    "password": "senha",
    "theme": "tema",
    "opening_balance_cents": "saldo inicial",
    "amount_cents": "valor",
    "date": "data",
    "description": "descrição",
    "category": "tipo de gasto",
    "installments": "parcelas",
    "card_id": "cartão",
    "nickname": "apelido",
    "tier": "modelo",
    "closing_day": "dia de fechamento",
    "due_day": "dia de vencimento",
    "name": "nome",
    "color": "cor",
    "logo": "logo",
    "file": "arquivo",
    "kind": "tipo de entrada",
    "month": "mês",
    "code": "código",
}


def describe(error: dict) -> str:
    kind, context = error["type"], error.get("ctx", {})
    match kind:
        case "missing":
            return "é obrigatório."
        case "string_too_short":
            return f"use pelo menos {context['min_length']} caracteres."
        case "string_too_long":
            return f"use no máximo {context['max_length']} caracteres."
        case "greater_than":
            return f"deve ser maior que {context['gt']}."
        case "greater_than_equal":
            return f"deve ser no mínimo {context['ge']}."
        case "less_than_equal":
            return f"deve ser no máximo {context['le']}."
        case "value_error":
            return str(context.get("error", "valor inválido."))
    return "valor inválido."


async def validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    error = exc.errors()[0]
    names = [part for part in error["loc"][1:] if isinstance(part, str)]
    if not names:
        return JSONResponse({"detail": "Dados inválidos. Revise o formulário."}, 422)
    field = FIELDS.get(names[-1], names[-1])
    return JSONResponse({"detail": f"Confira o campo {field}: {describe(error)}"}, 422)


def install(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_error)
