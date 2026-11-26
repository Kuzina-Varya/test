from confluent_kafka.admin import AdminClient
from testcontainers.community.kafka import KafkaContainer


def test_kafka_connection():
    kafka = KafkaContainer("confluentinc/cp-kafka:7.6.0").with_kraft()

    try:
        kafka.start(timeout=180)

        admin = AdminClient({
            "bootstrap.servers": kafka.get_bootstrap_server(),
            "broker.address.family": "v4",
        })
        metadata = admin.list_topics(timeout=90)
        assert metadata.brokers
    finally:
        kafka.stop()
