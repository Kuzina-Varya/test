
from sqlalchemy import create_engine, inspect

from app.models import Base, Order
from tests.factories import postgres_container


def test_postgres():
    with postgres_container() as postgres:
        engine = create_engine(postgres.get_connection_url())
        try:
            Base.metadata.create_all(engine)
            assert inspect(engine).has_table(Order.__tablename__)
        finally:
            engine.dispose()
