
from sqlalchemy import create_engine, inspect
from testcontainers.community.postgres import PostgresContainer

from app.models import Base, Order


def test_postgres():
    with PostgresContainer("postgres:16-alpine", driver="psycopg") as postgres:
        engine = create_engine(postgres.get_connection_url())

        Base.metadata.create_all(engine)

        assert inspect(engine).has_table(Order.__tablename__)

        engine.dispose()
