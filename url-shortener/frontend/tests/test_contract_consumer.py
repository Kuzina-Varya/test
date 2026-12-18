import os
from pathlib import Path

from pact import Pact, match

from frontend.client import shorten_url

PACT_DIR = Path(__file__).resolve().parents[2] / "pacts"
SHORT_URL = "http://localhost:8000/s/Ab3_xYz9"


def test_consumer_generates_create_link_pact():
    pact = Pact("streamlit-url-shortener", "fastapi-url-shortener").with_specification("V4")
    (
        pact.upon_receiving("a request to shorten an HTTP URL")
        .with_request("POST", "/api/links")
        .with_body({"long_url": "http://example.com"}, content_type="application/json")
        .will_respond_with(201)
        .with_body(
            {"short_url": match.regex(SHORT_URL, regex=r"^http://localhost:8000/s/[A-Za-z0-9_-]{8}$")},
            content_type="application/json",
        )
    )

    with pact.serve(addr="127.0.0.1") as server:
        assert shorten_url(str(server.url), "http://example.com") == SHORT_URL

    pact.write_file(Path(os.getenv("PACT_OUTPUT_DIR", PACT_DIR)), overwrite=True)
