# Anomaly Detection Service — Backend Core

Чекпойнт 4 годового проекта (программный трек, PRO).

Сервис предоставляет HTTP API для работы с моделью Tiny U-Net (`wisdom-cp3-2026`), которая выделяет предметы на RGB-D изображениях WISDOM-Real. В рамках Backend Core реализованы каркас FastAPI, конфигурация, подключение PostgreSQL, ORM-модели, миграции и системные маршруты.

## Стек технологий

- Python 3.12, `uv` — окружение и зависимости;
- FastAPI и Uvicorn — HTTP API;
- Pydantic v2 и Pydantic Settings — типизированные схемы и настройки;
- PostgreSQL и SQLAlchemy ORM — хранение данных;
- Psycopg — драйвер PostgreSQL;
- Alembic — миграции базы данных.

## Структура Backend Core

```text
anomaly_detection_service/
├── app/
│   ├── main.py                     # точка входа FastAPI
│   ├── api/v1/system.py            # /info, /health
│   ├── core/config.py              # конфигурация приложения
│   ├── db/
│   │   ├── base.py                 # базовый класс ORM
│   │   └── session.py              # engine, SessionLocal, get_db
│   ├── models/
│   │   ├── user.py                 # пользователи
│   │   ├── model_version.py        # версии модели
│   │   └── prediction_history.py   # история предсказаний
│   └── schemas/system.py           # InfoResponse, HealthResponse
├── alembic/                        # миграции
├── alembic.ini
├── .env.example
├── .gitignore
└── requirements.txt
```

## Локальный запуск

Все команды установки Python-зависимостей, миграций и запуска приложения выполняются из каталога `anomaly_detection_service`.

### 1. Виртуальное окружение и зависимости

```bash
uv venv --python 3.12
source .venv/bin/activate
```

На Linux x86-64:

```bash
uv pip install -r requirements.txt
```

На macOS (Apple Silicon) установите зависимости с обычной сборкой PyTorch, без суффикса `+cpu`, указанного в Linux-варианте `requirements.txt`:

```bash
uv pip install fastapi "uvicorn[standard]" sqlalchemy alembic \
  pydantic-settings "psycopg[binary]" pyjwt python-multipart \
  "torch==2.10.0" "numpy>=1.26,<3" "opencv-python-headless>=4.10,<5" \
  pytest httpx ruff mypy
```

### 2. PostgreSQL

Требуется запущенный сервер PostgreSQL. Для локальной разработки на macOS можно использовать Homebrew:

```bash
brew install postgresql@17
brew services start postgresql@17
"$(brew --prefix postgresql@17)/bin/psql" -d postgres
```

В консоли PostgreSQL один раз создайте пользователя и базу данных (если их ещё нет):

```sql
CREATE ROLE anomaly_user WITH LOGIN;
\password anomaly_user
CREATE DATABASE anomaly_db OWNER anomaly_user;
\q
```

При выполнении `\password` введите собственный пароль.

### 3. Конфигурация

Создайте локальный `.env`, если он отсутствует:

```bash
test -f .env || cp .env.example .env
```

| Переменная | Назначение |
| --- | --- |
| `APP_NAME` | Название сервиса |
| `APP_VERSION` | Версия API-сервиса |
| `DATABASE_URL` | Строка подключения SQLAlchemy к PostgreSQL |

Укажите в `.env` фактические параметры подключения. Пример формата:

```dotenv
APP_NAME="Anomaly Detection Service"
APP_VERSION=0.1.0
DATABASE_URL=postgresql+psycopg://anomaly_user:change-me@localhost:5432/anomaly_db
```

Замените `change-me` собственным паролем; специальные символы в пароле URI должны быть URL-кодированы. `.env` не добавляется в Git. `.env.example` — шаблон без реальных секретов.

### 4. Миграции

```bash
alembic upgrade head
alembic current
alembic check
```

`upgrade head` применяет актуальную миграцию, `current` показывает версию схемы, а `check` проверяет, совпадает ли структура БД с ORM-моделями. На текущей схеме ожидается сообщение `No new upgrade operations detected.`

### 5. Запуск FastAPI

```bash
uvicorn app.main:app --reload
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- OpenAPI: <http://127.0.0.1:8000/openapi.json>

## Системные маршруты

| Метод | Путь | Назначение | HTTP-коды |
| --- | --- | --- | --- |
| GET | `/info` | Назначение сервиса, его версия и версия модели | 200 |
| GET | `/health` | Проверка готовности БД и ML-модели | 200, 503 |

Оба системных маршрута доступны без JWT.

Пример запроса информации:

```bash
curl -sS http://127.0.0.1:8000/info
```

Пример ответа:

```json
{
  "name": "Anomaly Detection Service",
  "version": "0.1.0",
  "description": "Object detection on RGB-D images",
  "model": "Tiny U-Net",
  "model_version": "wisdom-cp3-2026"
}
```

Проверка готовности:

```bash
curl -i http://127.0.0.1:8000/health
```

При работающей базе данных и успешной загрузке модели ожидается HTTP 200:

```json
{
  "status": "ok",
  "database_ready": true,
  "model_ready": true
}
```

Если база данных или модель недоступны, маршрут возвращает HTTP 503 со статусом `unavailable` и соответствующим признаком готовности.

## База данных

| Таблица | Назначение |
| --- | --- |
| `users` | Пользователи, уникальное имя и хеш пароля |
| `model_versions` | Метаданные модели и уникальная версия |
| `prediction_history` | Пользователь, версия модели, входные и выходные данные в JSON, время предсказания |

История связана с пользователями и версиями модели внешними ключами. Схема создаётся миграциями Alembic, а не вызовом `create_all()`.

`app.db.session.get_db` предоставляет синхронную сессию SQLAlchemy через `Depends` и закрывает её по окончании запроса. ML-модуль сохраняет результат предсказания в `prediction_history`; входные данные в истории содержат размеры кадра, а не исходные файлы изображений.

## Интеграция с остальными участниками

Backend Core готов к подключению ML-маршрутов. На текущем этапе в `app/main.py` подключён системный роутер. Для подключения `/models` и `/forward` необходимо завершить реализацию `app.api.deps` с `get_db` и `get_current_user` (JWT) и включить `app.api.v1.models.router` без префикса.

Подробнее об инференсе, форматах входных данных и примерах запросов после интеграции: [документация ML-модуля](app/ml/README.md).

Настройка JWT, контейнеризации и финальных API-тестов относится к другим частям командного чекпойнта и не входит в текущую реализацию Backend Core.
