import socket
from contextlib import contextmanager
from threading import Thread
from time import monotonic, sleep

import httpx
import uvicorn


@contextmanager
def serve_api(app_factory):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        address = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app_factory(address), log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            wait_for_http(f"{address}/openapi.json", thread.is_alive)
            yield address
        finally:
            server.should_exit = True
            thread.join(timeout=10)


def wait_for_http(url, is_running):
    deadline = monotonic() + 30
    while monotonic() < deadline and is_running():
        try:
            if httpx.get(url, timeout=0.5).status_code == 200:
                return
        except httpx.RequestError:
            pass
        sleep(0.1)
    raise RuntimeError(f"Server did not become ready at {url}")
