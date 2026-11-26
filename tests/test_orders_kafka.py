
import logging
from uuid import uuid4

from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session

from confluent_kafka import Producer, Consumer
from confluent_kafka.admin import AdminClient, NewTopic

from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.kafka import KafkaContainer

from app.models import Base, Order
from app.orders import create_order
from app.notifications import process_notification
from tests.factories import OrderFactory


def test_order_to_kafka(caplog):
    caplog.set_level(logging.INFO, logger="app.notifications")

    with PostgresContainer("postgres:16-alpine", driver="psycopg") as postgres:

        kafka = KafkaContainer(
            "confluentinc/cp-kafka:7.6.0"
        ).with_kraft()

        engine = None

        try:
            # 1. Запускаем Kafka
            kafka.start(timeout=180)
            address = kafka.get_bootstrap_server()

            # 2. Создаём топик
            topic = "orders.created"

            admin = AdminClient({
                "bootstrap.servers": address,
                "broker.address.family": "v4"
            })

            futures = admin.create_topics([
                NewTopic(
                    topic,
                    num_partitions=1,
                    replication_factor=1
                )
            ])

            futures[topic].result(timeout=30)

            # 3. Подключаем PostgreSQL
            engine = create_engine(postgres.get_connection_url())
            Base.metadata.create_all(engine)

            # 4. Создаём три предварительных заказа через фабрику
            with Session(engine) as session:
                initial_orders = OrderFactory.build_batch(3)

                session.add_all(initial_orders)
                session.commit()

                initial_count = len(initial_orders)

            # Проверяем предварительное заполнение БД
            with Session(engine) as session:
                count = session.scalar(
                    select(func.count()).select_from(Order)
                )

                assert count == initial_count

            print("Предварительно создано заказов:", initial_count)

            # 5. Создаём новый заказ через фабрику
            order = OrderFactory.build()

            producer = Producer({
                "bootstrap.servers": address,
                "broker.address.family": "v4"
            })

            # 6. Вызываем сервис orders
            with Session(engine) as session:
                result = create_order(order, session, producer)

                order_id = result.id
                item_name = result.item_name
                quantity = result.quantity

            # 7. Проверяем запись заказа в PostgreSQL
            with Session(engine) as session:
                saved = session.get(Order, order_id)

                assert saved is not None
                assert saved.id == order_id
                assert saved.item_name == item_name
                assert saved.quantity == quantity

                total_count = session.scalar(
                    select(func.count()).select_from(Order)
                )

                assert total_count == initial_count + 1

            print("Заказ сохранён в PostgreSQL:", order_id)
            print("Всего заказов в БД:", total_count)

            # 8. Создаём Kafka Consumer
            consumer = Consumer({
                "bootstrap.servers": address,
                "broker.address.family": "v4",
                "group.id": f"test-{uuid4()}",
                "auto.offset.reset": "earliest"
            })

            try:
                consumer.subscribe([topic])

                # 9. Вызываем сервис notifications
                event = process_notification(
                    consumer,
                    timeout=30
                )

                # 10. Проверяем полученное событие
                assert event["id"] == order_id
                assert event["item_name"] == item_name

                # 11. Проверяем логирование
                assert f"id={order_id}" in caplog.text
                assert f"товар={item_name}" in caplog.text

                print("Сервис notifications получил:", event)
                print("Логирование проверено")

            finally:
                consumer.close()

        finally:
            if engine is not None:
                engine.dispose()

            kafka.stop()
