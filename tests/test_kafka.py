from confluent_kafka.admin import AdminClient

from tests.factories import kafka_container


def test_kafka_connection():
    with kafka_container() as kafka:

        admin = AdminClient({
            "bootstrap.servers": kafka.get_bootstrap_server(),
            "broker.address.family": "v4",
        })
        metadata = admin.list_topics(timeout=90)
        assert metadata.brokers
