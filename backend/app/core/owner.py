"""Single-owner access for the hosted workspace."""

from hmac import compare_digest, digest

from fastapi import FastAPI, Request
from starlette.responses import JSONResponse, Response

COOKIE = "__Host-trace"


def protect_workspace(app: FastAPI, key: str) -> None:
    """Require owner access before parsing any request body. Deny all if unconfigured."""
    secret = key.strip().encode()
    token = digest(secret, b"trace-owner-session-v1", "sha256").hex().encode()

    @app.middleware("http")
    async def authorize(request: Request, call_next) -> Response:
        session = request.url.path == "/api/v1/session"
        if len(secret) < 32:
            response = JSONResponse({"detail": "Workspace access is unavailable."}, status_code=503)
        elif request.headers.get("x-trace-request") != "1":
            response = JSONResponse({"detail": "Owner access required."}, status_code=401)
        elif session and request.method == "POST":
            if compare_digest(request.headers.get("x-trace-key", "").encode(), secret):
                response = JSONResponse({"ok": True})
                response.set_cookie(COOKIE, token.decode(), secure=True, httponly=True, samesite="strict")
            else:
                response = JSONResponse({"detail": "Invalid access key."}, status_code=401)
        elif session and request.method == "DELETE":
            response = JSONResponse({"ok": True})
            response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict")
        elif compare_digest(request.cookies.get(COOKIE, "").encode(), token):
            response = await call_next(request)
        else:
            response = JSONResponse({"detail": "Owner access required."}, status_code=401)
        response.headers["Cache-Control"] = "private, no-store"
        return response
