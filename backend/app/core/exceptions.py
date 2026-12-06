"""Application errors and consistent HTTP error envelopes."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class NotReadyError(Exception):
    """A planned capability is not yet available."""

def register_exception_handlers(app: FastAPI) -> None:
    """Map expected application errors to stable API responses."""
    @app.exception_handler(NotReadyError)
    async def not_ready(_request: Request, exc: NotReadyError) -> JSONResponse:
        return JSONResponse(status_code=501, content={"detail": str(exc), "code": "not_implemented"})
