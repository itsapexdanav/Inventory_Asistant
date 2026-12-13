"""Render full-stack serving and ephemeral-database safety, without network calls."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.main import FrontendFiles, app


def test_frontend_serves_routes_but_never_turns_missing_api_or_assets_into_html(tmp_path):
    (tmp_path / "index.html").write_text("<html>Inventory frontend</html>", encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/app.js").write_text("console.log('asset');", encoding="utf-8")
    isolated = FastAPI()
    isolated.mount("/", FrontendFiles(directory=tmp_path, html=True))
    with TestClient(isolated) as client:
        assert client.get("/").status_code == 200
        route = client.get("/agents", headers={"Accept": "text/html"})
        assert route.status_code == 200 and "Inventory frontend" in route.text
        assert client.get("/assets/app.js").status_code == 200
        assert client.get("/api/v1/missing", headers={"Accept": "text/html"}).status_code == 404
        assert client.get("/assets/missing.js", headers={"Accept": "text/html"}).status_code == 404
        assert client.get("/missing.js", headers={"Accept": "text/html"}).status_code == 404


def test_render_refuses_ephemeral_sqlite_before_serving(monkeypatch):
    from backend.app.config import settings

    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "app_access_token", "offline-test-token")
    monkeypatch.setattr(settings, "database_url", "sqlite:///./never-created.db")
    with pytest.raises(RuntimeError, match="persistent PostgreSQL"):
        with TestClient(app):
            pass
