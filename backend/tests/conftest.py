"""The real app, on a real server and port, with its own fresh database, serving a small made-up frontend."""

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import uvicorn

from app.main import create_app


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A built frontend, with a file beside it that must never be served."""
    root = tmp_path_factory.mktemp("site")
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>the page</title>")
    (dist / "assets" / "app.js").write_text("console.log('the script')")
    (root / "secret.txt").write_text("outside the frontend")
    return dist


@pytest.fixture(scope="module")
def database(tmp_path_factory: pytest.TempPathFactory) -> str:
    return f"sqlite:///{tmp_path_factory.mktemp('db') / 'calculator.db'}"


@pytest.fixture(scope="module")
def server(site: Path, database: str) -> Iterator[tuple[str, int]]:
    # The port is bound here and the socket handed to uvicorn, so no other process can take it in between.
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    running = uvicorn.Server(uvicorn.Config(create_app(site, database), log_level="warning"))
    thread = threading.Thread(target=running.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not running.started:
        if not thread.is_alive():
            raise RuntimeError("The server stopped before it started: see its log above")
        if time.monotonic() > deadline:
            raise RuntimeError("The server did not start within 10 seconds")
        time.sleep(0.01)
    yield "127.0.0.1", port
    running.should_exit = True
    thread.join(timeout=10)
    listener.close()
