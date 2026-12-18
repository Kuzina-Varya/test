from unittest.mock import call, create_autospec, patch

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.storage import PostgresLinks


@pytest.fixture
def links():
    return create_autospec(PostgresLinks, instance=True, spec_set=True)


@pytest.fixture
def client(links):
    with TestClient(create_app(links)) as client:
        links.initialize.assert_called_once_with()
        yield client


def test_create_link(client, links):
    links.insert.return_value = True

    response = client.post("/api/links", json={"long_url": "http://example.com"})

    assert response.status_code == 201
    short_url = response.json()["short_url"]
    assert short_url.startswith("http://localhost:8000/s/")
    short_code = short_url.rsplit("/", 1)[1]
    assert len(short_code) == 8
    links.insert.assert_called_once_with(short_code, "http://example.com/")


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"long_url": 17},
        {"long_url": "example.com"},
        {"long_url": "ftp://example.com"},
        {"long_url": "http:/example.com"},
        {"long_url": "https://example.com/bad path"},
        {"long_url": "https://localhost:99999"},
        {"long_url": "https://" + "a" * 2048},
    ],
)
def test_invalid_url_is_not_saved(client, links, payload):
    assert client.post("/api/links", json=payload).status_code == 422
    links.insert.assert_not_called()


def test_retries_duplicate_code(client, links):
    links.insert.side_effect = [False, True]
    long_url = "https://example.com/page?q=1"

    with patch("backend.main.secrets.token_urlsafe", side_effect=["Taken_01", "Unique_2"]):
        response = client.post("/api/links", json={"long_url": long_url})

    assert response.status_code == 201
    assert response.json() == {"short_url": "http://localhost:8000/s/Unique_2"}
    assert links.insert.call_args_list == [call("Taken_01", long_url), call("Unique_2", long_url)]


def test_returns_503_when_retries_are_exhausted(client, links):
    links.insert.return_value = False

    response = client.post("/api/links", json={"long_url": "https://example.com"})

    assert response.status_code == 503
    assert links.insert.call_count == 10


def test_redirects_to_original_url(client, links):
    long_url = "https://example.com/page?q=1#details"
    links.get.return_value = long_url

    response = client.get("/s/Unique_2", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == long_url
    links.get.assert_called_once_with("Unique_2")


def test_unknown_code_returns_404(client, links):
    links.get.return_value = None

    assert client.get("/s/missing", follow_redirects=False).status_code == 404
    links.get.assert_called_once_with("missing")
