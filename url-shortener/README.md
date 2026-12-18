# Сервис сокращения ссылок

FastAPI создаёт короткие ссылки и выполняет перенаправления, PostgreSQL хранит соответствия, а Streamlit предоставляет форму для ввода URL.

## Локальный запуск

Выполняйте команды из каталога `url-shortener`. Нужен Python 3.11 и PostgreSQL. Для варианта с Compose понадобится запущенный Docker.

```sh
python -m venv .venv
```

Активируйте окружение командой `./.venv/Scripts/Activate.ps1` в PowerShell или `source .venv/bin/activate` в Bash. Установите зависимости и запустите PostgreSQL.

```sh
python -m pip install -r requirements.txt
docker compose up -d --wait
```

Запустите API и интерфейс в двух терминалах с активированным окружением.

```sh
python -m uvicorn backend.main:app
python -m streamlit run frontend/app.py
```

Интерфейс доступен на [localhost:8501](http://localhost:8501), схема API — на [localhost:8000/docs](http://localhost:8000/docs).

| Переменная | Значение по умолчанию |
| --- | --- |
| `DATABASE_URL` — подключение API к PostgreSQL | `postgresql://url_shortener:url_shortener@127.0.0.1:5432/url_shortener` |
| `PUBLIC_BASE_URL` — адрес API в выдаваемых ссылках | `http://localhost:8000` |
| `API_BASE_URL` — адрес API для Streamlit | `http://localhost:8000` |
| `E2E_DATABASE_URL` — подключение E2E к PostgreSQL | Строка подключения из первой строки таблицы |

Для собственной установки PostgreSQL задайте `DATABASE_URL` и `E2E_DATABASE_URL`. Роль должна иметь право создать таблицу `short_links`. Compose сохраняет данные в томе `short-links`.

| Запрос | Результат |
| --- | --- |
| `POST /api/links` с телом `{"long_url":"http://example.com"}` | `201`, тело `{"short_url":"http://localhost:8000/s/Ab3_xYz9"}` с новым восьмисимвольным кодом |
| `POST /api/links` с некорректным URL | `422` |
| `GET /s/Ab3_xYz9` для сохранённого кода | `307` и исходный адрес в заголовке `Location` |
| `GET /s/unknown` | `404` |

При создании API нормализует HTTP(S) URL, например добавляет `/` к адресу без пути.

## 1 Модульные тесты и покрытие

Тесты API подменяют хранилище, а тесты SQL-адаптера подменяют соединение psycopg. PostgreSQL для этого запуска не нужен.

```sh
python -m pytest backend/tests/test_api.py backend/tests/test_storage.py --cov --cov-report=term-missing --cov-report=json:artifacts/coverage.json --cov-report=html:artifacts/coverage-html
python scripts/check_branch_coverage.py
```

Скрипт проверяет порог 75% по числу исполненных ветвей. HTML-отчёт открывается из `artifacts/coverage-html/index.html`.

## 2 Контрактные тесты

```sh
python -m pytest frontend/tests/test_contract_consumer.py
python -m pytest backend/tests/test_contract_provider.py
```

Потребитель вызывает клиентскую функцию против Pact mock server и записывает JSON в `pacts/`. Провайдер читает этот контракт и проверяет реальное FastAPI-приложение по HTTP с подменённым хранилищем. Контракт проверяет код `201`, тип ответа и формат короткой ссылки.

## 3 Сквозные тесты

Оставьте PostgreSQL запущенным. Pytest сам запускает backend и Streamlit на свободных портах.

```sh
python -m playwright install chromium
python -m pytest e2e
```

Успешный сценарий проверяет ссылку в интерфейсе и перенаправление на исходный URL. Второй сценарий проверяет сообщение об ошибке и отсутствие короткой ссылки.

## 4 GitVerse Actions

Workflow `../.gitverse/workflows/ci.yaml` запускается при push на `ubuntu-latest`. Он устанавливает зависимости, выполняет модульные тесты, проверяет порог покрытия и сравнивает заново сгенерированный Pact с версией в Git. Для удалённого запуска включите CI/CD в репозитории GitVerse. [Документация GitVerse о workflow](https://gitverse.ru/docs/cicd/docs/workflow)
