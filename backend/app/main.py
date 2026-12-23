from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import errors
from app.config import get_settings
from app.routers import auth, cards, dashboard, expenses, incomes, partner, payments, profile
from app.security import LoginLimiter

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def create_app() -> FastAPI:
    app = FastAPI(title="FinControl", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    app.state.login_limiter = LoginLimiter()
    errors.install(app)

    @app.middleware("http")
    async def check_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and request.method not in SAFE_METHODS:
            same = urlsplit(origin).netloc == request.headers.get("host")
            if not same and origin not in get_settings().allowed_origins:
                return JSONResponse({"detail": "Origem não permitida."}, 403)
        return await call_next(request)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in (auth, profile, cards, expenses, incomes, payments, partner, dashboard):
        app.include_router(module.router)
    return app


app = create_app()
