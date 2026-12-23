import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def static_client(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>FinControl</title>", encoding="utf-8")
    (dist / "assets" / "app-abc.js").write_text("1", encoding="utf-8")
    (dist / "favicon.png").write_bytes(b"png")
    (tmp_path / ".env").write_text("SEGREDO", encoding="utf-8")
    return TestClient(create_app(static_dir=dist))


@pytest.mark.parametrize("path", ["/", "/gastos"])
def test_spa_route_returns_index(static_client, path):
    response = static_client.get(path)
    assert response.status_code == 200
    assert "<title>FinControl</title>" in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_files_served(static_client):
    assert "immutable" in static_client.get("/assets/app-abc.js").headers["cache-control"]
    assert static_client.get("/favicon.png").content == b"png"
    assert static_client.get("/assets/nao-existe.js").status_code == 404


def test_unknown_api_is_json_404(static_client):
    response = static_client.get("/api/nada")
    assert response.status_code == 404
    assert response.json() == {"detail": "Endereço não encontrado."}


@pytest.mark.parametrize("path", ["/..%2f.env", "/%2e%2e/.env", "/assets/..%2f..%2f.env", "/..%5c.env"])
def test_path_traversal_blocked(static_client, path):
    assert "SEGREDO" not in static_client.get(path).text


def test_security_headers(static_client):
    for path in ("/", "/api/health"):
        headers = static_client.get(path).headers
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["x-frame-options"] == "DENY"
        assert headers["referrer-policy"] == "same-origin"
