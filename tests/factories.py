from contextlib import contextmanager

import factory
from factory.fuzzy import FuzzyInteger
from testcontainers.community.kafka import KafkaContainer
from testcontainers.community.postgres import PostgresContainer

from app.models import Order


def postgres_container():
    return PostgresContainer("postgres:16-alpine", driver="psycopg")


@contextmanager
def kafka_container():
    kafka = KafkaContainer("confluentinc/cp-kafka:7.6.0").with_kraft()
    try:
        kafka.start(timeout=180)
        yield kafka
    finally:
        kafka.stop()


class OrderFactory(factory.Factory):
    class Meta:
        model = Order

    item_name = factory.Faker("word")
    quantity = FuzzyInteger(1, 10)
