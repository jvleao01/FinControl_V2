from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse

from app import errors
from app.config import get_settings
from app.routers import auth, cards, dashboard, expenses, incomes, partner, payments, profile
from app.security import LoginLimiter

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


def serve_frontend(app: FastAPI, dist: Path) -> None:
    """Entrega o React compilado; rotas do site desconhecidas aqui voltam ao index.html."""
    root = dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        file = (root / path).resolve()
        if file.is_relative_to(root) and file.is_file() and file.name != "index.html":
            hashed = path.startswith("assets/")
            cache = "public, max-age=31536000, immutable" if hashed else "public, max-age=3600"
            return FileResponse(file, headers={"Cache-Control": cache})
        if path.startswith("assets/"):
            raise HTTPException(404, "Arquivo não encontrado.")
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})


def create_app(static_dir: Path = DIST) -> FastAPI:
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
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in (auth, profile, cards, expenses, incomes, payments, partner, dashboard):
        app.include_router(module.router)

    @app.get("/api/{path:path}", include_in_schema=False)
    def unknown_api(path: str) -> None:
        raise HTTPException(404, "Endereço não encontrado.")

    if (static_dir / "index.html").is_file():
        serve_frontend(app, static_dir)
    return app


app = create_app()
