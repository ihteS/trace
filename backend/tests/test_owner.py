"""Check fail-closed hosted access and owner sessions."""

import secrets

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.owner import protect_workspace


def test_workspace_session():
    key = secrets.token_urlsafe(32)
    app = FastAPI()
    protect_workspace(app, key)
    with TestClient(app, base_url="https://trace.test") as client:
        client.headers["X-Trace-Request"] = "1"
        assert client.get("/openapi.json").status_code == 401
        assert client.post("/api/v1/session", headers={"X-Trace-Key": "wrong"}).status_code == 401
        response = client.post("/api/v1/session", headers={"X-Trace-Key": key})
        assert response.status_code == 200
        cookie = response.headers["set-cookie"].lower()
        assert all(flag in cookie for flag in ["httponly", "secure", "samesite=strict"])
        assert key not in cookie
        response = client.get("/openapi.json")
        assert response.status_code == 200
        assert "no-store" in response.headers["cache-control"]
        del client.headers["X-Trace-Request"]
        assert client.get("/openapi.json").status_code == 401
        client.headers["X-Trace-Request"] = "1"
        assert client.delete("/api/v1/session").status_code == 200
        assert client.get("/openapi.json").status_code == 401


def test_missing_key_blocks_all_access():
    app = FastAPI()
    protect_workspace(app, "")
    with TestClient(app) as client:
        assert client.get("/openapi.json").status_code == 503
