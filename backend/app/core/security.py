"""Authentication extension point.

Add authenticated principal dependencies here before multi-user access is enabled.
"""
from fastapi import HTTPException


def require_principal() -> None:
    """Deny access until authentication and ownership checks exist."""
    raise HTTPException(status_code=501, detail="Authentication is not implemented")
