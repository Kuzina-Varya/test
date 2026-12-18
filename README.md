# Интеграционное тестирование заказов

[Лабораторная работа по RAG с GigaChat](rag-lab/README.md)

Сервис `orders` сохраняет заказ в PostgreSQL и публикует событие в топик Kafka `orders.created`. Сервис `notifications` читает событие и записывает идентификатор и название товара в лог.

## Запуск на Windows

Установите Python 3.11 и Docker Desktop. Запустите Docker Desktop с Linux-контейнерами и дождитесь, пока `docker version` покажет версию сервера.

Из корня репозитория выполните в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Testcontainers запускает и удаляет контейнеры PostgreSQL и Kafka. При первом запуске Docker скачивает образы.

## Сквозной сценарий

`tests/test_orders_kafka.py` создаёт фабрикой три заказа для предварительного заполнения БД и ещё один для вызова `orders`. Тест проверяет сохранённые поля заказа, затем вызывает `notifications` и проверяет содержимое сообщения из Kafka и запись в логе.
