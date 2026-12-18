from unittest.mock import MagicMock, patch

import pytest

from backend.storage import PostgresLinks


@pytest.fixture
def storage():
    with patch("backend.storage.psycopg.connect") as connect:
        connection = MagicMock()
        connect.return_value.__enter__.return_value = connection
        yield PostgresLinks("test-dsn"), connection
        connect.assert_called_once_with("test-dsn")


def test_initialize_creates_table(storage):
    links, connection = storage

    links.initialize()

    sql, = connection.execute.call_args.args
    assert "CREATE TABLE IF NOT EXISTS short_links" in sql
    assert "PRIMARY KEY" in sql


@pytest.mark.parametrize(("rowcount", "inserted"), [(1, True), (0, False)])
def test_insert_handles_conflicts_and_binds_parameters(storage, rowcount, inserted):
    links, connection = storage
    connection.execute.return_value.rowcount = rowcount

    assert links.insert("Example1", "https://example.com/?q='") is inserted

    sql, parameters = connection.execute.call_args.args
    assert "ON CONFLICT (short_code) DO NOTHING" in sql
    assert parameters == ("Example1", "https://example.com/?q='")


@pytest.mark.parametrize(("row", "expected"), [(("https://example.com",), "https://example.com"), (None, None)])
def test_get_retrieves_existing_or_missing_url(storage, row, expected):
    links, connection = storage
    connection.execute.return_value.fetchone.return_value = row

    assert links.get("Example1") == expected

    sql, parameters = connection.execute.call_args.args
    assert "WHERE short_code = %s" in sql
    assert parameters == ("Example1",)
