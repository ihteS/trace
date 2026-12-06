"""Shared API contracts."""
from pydantic import BaseModel


class MessageResponse(BaseModel):
    """Simple status message."""
    detail: str

class ErrorResponse(BaseModel):
    """Expected application error."""
    detail: str
    code: str
