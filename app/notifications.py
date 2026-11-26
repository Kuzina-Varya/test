
import json
import logging

from confluent_kafka import Consumer, KafkaException


logger = logging.getLogger(__name__)


def process_notification(consumer: Consumer, timeout=30):
    message = consumer.poll(timeout)

    if message is None:
        raise TimeoutError("Сообщение из Kafka не получено")

    if message.error():
        raise KafkaException(message.error())

    event = json.loads(message.value().decode("utf-8"))

    logger.info(
        "Получен новый заказ: id=%s, товар=%s",
        event["id"],
        event["item_name"]
    )

    return event
