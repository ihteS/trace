"""Run the local API with an event loop compatible with async Psycopg on Windows."""

import asyncio
import sys

import uvicorn


def selector_loop_factory() -> asyncio.AbstractEventLoop:
    """Give Uvicorn an explicit selector loop for async Psycopg on Windows."""
    return asyncio.SelectorEventLoop()


def main() -> None:
    """Start the development API with the platform's compatible event loop."""
    loop = "app.__main__:selector_loop_factory" if sys.platform == "win32" else "auto"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, loop=loop)


if __name__ == "__main__":
    main()
