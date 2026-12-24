# Anomaly Detection Service — Backend Core

Чекпойнт 4 годового проекта (программный трек, PRO).

Сервис предоставляет HTTP API для работы с моделью Tiny U-Net (wisdom-cp3-2026), которая выделяет предметы на RGB-D изображениях WISDOM-Real. Реализованы каркас FastAPI, конфигурация, PostgreSQL, ORM-модели, миграции Alembic, JWT-авторизация, статистика вызовов, история предсказаний и контейнеризация.

## Команда и вклад участников: 

**Участник 1 - Казаков Максимиллиан Эдуардович: ML / Forward** 

Упаковка DL-модели Tiny U-Net версии wisdom-cp3-2026 и инференс. Реализованы маршруты POST /forward и GET /models. Подготовлены примеры RGB-D в examples/ и документация ML-модуля. Дополнительно: сохранение весов и интеграция с базой через PredictionHistory. Оформление README по своей части.

**Участник 2 - Абдуллаев Артур Дамирович: Архитектор БД**

Каркас FastAPI, конфигурация через pydantic-settings, подключение PostgreSQL. ORM-модели User, ModelVersion и PredictionHistory, миграции Alembic. Маршруты GET /info и GET /health. Подготовлены .env.example, .gitignore и раздел README про локальный запуск.

**Участник 3 - Хачатрян Виктория Седраковна: Security и DevOps**

JWT-авторизация: хеширование паролей bcrypt, создание и проверка токенов в app/core/security.py, зависимость get_current_user в app/api/deps.py. Маршруты POST /auth/register, POST /auth/login, защищённый DELETE /history и GET /stats. Middleware статистики считает число вызовов и квантили времени ответа p50, p95 и p99. Docker: Dockerfile с non-root пользователем appuser и автозапуском миграций, .dockerignore, docker-compose.yml с PostgreSQL и приложением, Docker-раздел README. Дополнительно проверены ruff, mypy, все маршруты вручную и запуск Docker с нуля.

**Участник 4 - Семёнова Виктория Александровна: Тестирование**

Создан pyproject.toml с настройками ruff, mypy и pytest. Написаны тесты pytest с TestClient в tests/conftest.py и tests/test_api.py: GET /info, GET /health, POST /forward с кодами 401 и 422 и основным сценарием 200, DELETE /history с кодами 401 и 204, GET /stats, регистрация и логин. Тесты используют SQLite в памяти и подмену get_db через dependency_overrides. Проверены Swagger UI, Docker Compose, non-root пользователь в контейнере, миграции Alembic и отсутствие секретов в репозитории. Оформлен Pull Request.

**Выполненные дополнительные пункты PRO для программного трека**

- Слоистая архитектура и зависимости через Depends для сессии БД и JWT.
- Миграции Alembic вместо create_all, шаблон .env.example.
- Docker: .dockerignore и запуск от non-root пользователя.
- GET /stats со статистикой вызовов и квантилями времени ответа, защищённый JWT маршрут DELETE /history.
- JWT-авторизация, секреты только через переменные окружения, .env добавлен в .gitignore.
- Чистый проход ruff и mypy, тесты pytest с TestClient.
- Проверено: ruff check . проходит без ошибок, mypy app/ без замечаний, pytest даёт 15 passed.

_Дополнительные замечания:_

- В рамках QA исправлены замечания ruff и mypy в файлах alembic/env.py, alembic/versions/97c6666a48b5_create_initial_tables.py, app/core/config.py и app/middleware/stats.py. Изменения касаются только стиля, импортов и аннотаций типов, логика не менялась.
- Маршрут GET /history в коде отсутствует, реализован только DELETE /history. В требованиях программного трека GET /history показан как пример, поэтому его не реализовывали.
- В pyproject.toml для mypy задан параметр explicit_package_bases = true. Без него mypy падает с ошибкой Duplicate module named models из-за совпадения имён app/models и app/api/v1/models.py.

## Стек технологий

- Python 3.12, uv - окружение и зависимости;
- FastAPI и Uvicorn - HTTP API;
- Pydantic v2 и Pydantic Settings - типизированные схемы и настройки;
- PostgreSQL и SQLAlchemy ORM - хранение данных;
- Psycopg - драйвер PostgreSQL;
- Alembic - миграции базы данных;
- PyJWT и bcrypt - авторизация и хеширование паролей;
- Docker и Docker Compose - контейнеризация;
- pytest, httpx, ruff, mypy - тесты и инженерная гигиена.

## Структура 

```text
anomaly_detection_service/
├── app/
│   ├── main.py                     # точка входа FastAPI
│   ├── api/
│   │   ├── deps.py                 # get_db, get_current_user (JWT)
│   │   └── v1/
│   │       ├── system.py           # /info, /health
│   │       ├── models.py           # /models, /forward
│   │       ├── auth.py             # /auth/register, /auth/login
│   │       ├── history.py          # DELETE /history
│   │       └── stats.py            # GET /stats
│   ├── core/
│   │   ├── config.py               # конфигурация приложения
│   │   └── security.py             # bcrypt, JWT
│   ├── db/
│   │   ├── base.py                 # базовый класс ORM
│   │   └── session.py              # engine, SessionLocal, get_db
│   ├── middleware/
│   │   └── stats.py                # middleware статистики
│   ├── models/
│   │   ├── user.py                 # пользователи
│   │   ├── model_version.py        # версии модели
│   │   └── prediction_history.py   # история предсказаний
│   └── schemas/
│       ├── system.py               # InfoResponse, HealthResponse
│       ├── prediction.py           # PredictionResponse, HistoryItem
│       ├── auth.py                 # UserCredentials, TokenResponse
│       └── stats.py                # StatsResponse, RouteStats
├── alembic/                        # миграции
├── alembic.ini
├── tests/                          # pytest + TestClient
├── examples/                       # примеры RGB-D для /forward
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
└── README.md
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
| `JWT_SECRET` | Секрет для подписи JWT |
| `JWT_ALGORITHM` | Алгоритм подписи JWT, по умолчанию `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Время жизни токена в минутах |
| `POSTGRES_PASSWORD` | Пароль пользователя PostgreSQL для Docker Compose |


Укажите в `.env` фактические параметры подключения. Пример формата:

```dotenv
APP_NAME="Anomaly Detection Service"
APP_VERSION=0.1.0
DATABASE_URL=postgresql+psycopg://anomaly_user:change-me@localhost:5432/anomaly_db
JWT_SECRET=change-me
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
POSTGRES_PASSWORD=change-me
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

## Запуск через Docker Compose

Сервис и PostgreSQL можно запустить в контейнерах.

1. Создайте локальный `.env`, если его ещё нет:

```bash
cp .env.example .env
```

В `.env` задайте `POSTGRES_PASSWORD` и `JWT_SECRET`. Файл `.env` не добавляется в Git.

2. Соберите и запустите сервис:

```bash
docker compose up -d --build
```

При старте контейнера `app` автоматически применяются миграции Alembic (`alembic upgrade head`), после чего запускается Uvicorn.

3. Проверьте статус:

```bash
docker compose ps
```

Ожидается `db` в статусе `healthy` и `app` в статусе `up`.

4. Swagger UI: <http://127.0.0.1:8000/docs>

5. Пример запроса:

```bash
curl -sS http://127.0.0.1:8000/info
```

6. Остановка:

```bash
docker compose down
```

Контейнер app запускается от непривилегированного пользователя appuser.

## Авторизация

Защищённые маршруты требуют JWT в заголовке `Authorization: Bearer <token>`.

- `POST /auth/register` - регистрация пользователя (`username`, `password`), ответ `201`.
- `POST /auth/login` - выдача JWT (`username`, `password`), ответ `200` с `access_token`.
- `GET /stats` - статистика вызовов и квантили времени ответа.
- `DELETE /history` - удаление истории предсказаний текущего пользователя, ответ `204`.

Без токена защищённые маршруты возвращают `401`. Пароли хранятся только в виде bcrypt-хеша.

Пример получения токена и защищённого запроса:

```bash
TOKEN=$(curl -sS -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"secret123"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -sS http://127.0.0.1:8000/forward \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@examples/066/rgb.png" \
  -F "depth=@examples/066/depth.png"
```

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

## ML-маршруты

- GET /models - публичный список версий модели.
- POST /forward - защищён JWT; принимает multipart/form-data (file, depth, опционально model_id), возвращает prediction, boxes, model_version, latency_ms.

## База данных

| Таблица | Назначение |
| --- | --- |
| `users` | Пользователи, уникальное имя и хеш пароля |
| `model_versions` | Метаданные модели и уникальная версия |
| `prediction_history` | Пользователь, версия модели, входные и выходные данные в JSON, время предсказания |

История связана с пользователями и версиями модели внешними ключами. Схема создаётся миграциями Alembic, а не вызовом `create_all()`.

`app.db.session.get_db` предоставляет синхронную сессию SQLAlchemy через `Depends` и закрывает её по окончании запроса. ML-модуль сохраняет результат предсказания в `prediction_history`; входные данные в истории содержат размеры кадра, а не исходные файлы изображений.

## Проверка качества и тесты

Из каталога `anomaly_detection_service`:

```bash
source .venv/bin/activate
ruff check .
mypy app/
pytest
```

Ожидаемый результат: ruff без ошибок, mypy app/ без замечаний, pytest — 15 passed (10 API-тестов и 5 тестов инференса).

- Для mypy в pyproject.toml указан explicit_package_bases = true, иначе возникает конфликт имён между app/models и app/api/v1/models.py.

## Интеграция с остальными участниками

ML-маршруты `/models` и `/forward` подключены в `app/main.py` и используют `get_db` и `get_current_user` из `app.api.deps`. Настройка JWT, middleware статистики и контейнеризация реализованы в рамках командного чекпойнта.

Подробнее об инференсе, форматах входных данных и примерах запросов: [документация ML-модуля](app/ml/README.md).
