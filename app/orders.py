
import json

from sqlalchemy.orm import Session
from confluent_kafka import Producer

from app.models import Order


def create_order(order: Order, session: Session, producer: Producer):
    session.add(order)
    session.commit()
    session.refresh(order)

    event = {
        "id": order.id,
        "item_name": order.item_name
    }

    errors = []

    def on_delivery(error, message):
        if error is not None:
            errors.append(str(error))

    producer.produce(
        "orders.created",
        value=json.dumps(event).encode("utf-8"),
        on_delivery=on_delivery
    )

    if producer.flush(10) != 0 or errors:
        raise RuntimeError("Не удалось доставить событие в Kafka")

    return order
