from pathlib import Path
from unittest.mock import create_autospec

from pact import Verifier

from backend.main import create_app
from backend.storage import PostgresLinks
from test_support import serve_api

PACT_FILE = Path(__file__).resolve().parents[2] / "pacts" / "streamlit-url-shortener-fastapi-url-shortener.json"


def test_provider_satisfies_create_link_pact():
    links = create_autospec(PostgresLinks, instance=True, spec_set=True)
    links.insert.return_value = True

    with serve_api(lambda _: create_app(links)) as address:
        (
            Verifier("fastapi-url-shortener", host="127.0.0.1")
            .add_transport(url=address)
            .add_source(PACT_FILE)
            .verify()
        )
