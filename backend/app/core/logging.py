"""Structured JSON logging setup."""
import logging

from pythonjsonlogger.json import JsonFormatter


def configure_logging() -> None:
    """Configure the process root logger."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
