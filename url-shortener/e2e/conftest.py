import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from backend.main import DEFAULT_DATABASE_URL, create_app
from backend.storage import PostgresLinks
from test_support import serve_api, wait_for_http

PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def frontend_url(tmp_path_factory):
    dsn = os.getenv("E2E_DATABASE_URL", DEFAULT_DATABASE_URL)
    logs = tmp_path_factory.mktemp("streamlit") / "streamlit.log"

    with serve_api(lambda address: create_app(PostgresLinks(dsn), address)) as api_url, logs.open("w", encoding="utf-8") as output:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = str(listener.getsockname()[1])

        address = f"http://127.0.0.1:{port}"
        process = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run", "frontend/app.py",
                "--server.headless=true", "--server.address=127.0.0.1",
                f"--server.port={port}", "--browser.gatherUsageStats=false",
            ],
            cwd=PROJECT,
            env={**os.environ, "API_BASE_URL": api_url},
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_for_http(f"{address}/_stcore/health", lambda: process.poll() is None)
            yield address
        except RuntimeError as error:
            raise RuntimeError(f"{error}\n{logs.read_text(encoding='utf-8', errors='replace')}") from error
        finally:
            process.terminate()
            process.wait(timeout=10)
