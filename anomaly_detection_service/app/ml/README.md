# Детектор предметов в контейнере

Модуль первой части чекпойнта 4. Tiny U-Net выделяет передний план. Каждая связная область после фильтрации получает рамку. Соприкасающиеся предметы могут объединяться. По этим рамкам нельзя определить SKU или установить, знаком ли предмет модели.

## Проверка без сервера

В каталоге `anomaly_detection_service` с Python 3.12 на Linux x86-64 выполните

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
OMP_NUM_THREADS=2 python -m pytest -q tests/test_inference.py
```

Веса входят в поставку. Для тестов сеть и датасет не нужны после установки зависимостей.

## Подключение к приложению

- Включите `app.api.v1.models.router` через `app.include_router(models.router)` без префикса. В контейнер нужно скопировать папку `app` вместе с `ml/wisdom.pt`. Для CPU можно начать с `OMP_NUM_THREADS=2`.
- Из `app.api.deps` импортируются `get_db` (синхронная SQLAlchemy Session на запрос) и `get_current_user` (проверка JWT, возвращает `app.models.user.User` с целочисленным `id`). Для проверки готовности есть `app.ml.loader.is_model_loaded()`. Первый вызов загружает веса.
- Нужна ORM-модель `app.models.model_version.ModelVersion` с полями id, name, architecture, version (unique), path. При первом обращении сервис регистрирует версию, если её ещё нет. Из БД пути к файлам для загрузки не читаются.
- В `app.models.prediction_history.PredictionHistory` ожидаются id, user_id, model_id, input_data и output_data (JSON), created_at с автоматическим заполнением. Вход хранит только width и height. Выход совпадает с ответом API. Схемы для чтения истории находятся в `app.schemas.prediction`. При выдаче истории учитывайте user_id.
- Для тестов маршрутов подменяйте зависимости через `app.dependency_overrides`. Для замены инференса используйте `app.services.ml_service.predict`, который возвращает пару из FrameInfo и списка Box.

## Запрос после подключения

Публичный `GET /models` возвращает список в поле `items`. Для `POST /forward` задайте JWT в переменной `TOKEN`. В [examples](../../examples) уже есть две пары PNG. Скачивать датасет не нужно. Выполните из каталога `anomaly_detection_service` при запущенном сервисе

```bash
curl -sS http://localhost:8000/models
for scene in 066 211; do
  echo "Сцена $scene"
  curl -sS http://localhost:8000/forward \
    -H "Authorization: Bearer $TOKEN" \
    -F "file=@examples/$scene/rgb.png" \
    -F "depth=@examples/$scene/depth.png"
  echo
done
```

В Swagger UI (`/docs`) после авторизации откройте `POST /forward` и нажмите **Try it out**. В поле `file` выберите `rgb.png`, в поле `depth` — `depth.png` из той же папки. Поле `model_id` можно оставить пустым.

При проверке на CPU модель выдала 6 рамок для [сцены 066](../../examples/066) и 2 для [сцены 211](../../examples/211). Это результаты модели. Фактическое число предметов может отличаться.

Примеры взяты из тестовой части [WISDOM-Real](https://sites.google.com/view/wisdom-dataset/dataset_links), UC Berkeley, [Danielczuk и др.](https://arxiv.org/abs/1809.05825), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Исходные PNG из `high-res/color_ims` и `high-res/depth_ims` с номерами 000066 и 000211 переименованы без изменения содержимого.

Для своих примеров используйте совмещённые RGB и обработанную 8-битную глубину с одним каналом или тремя одинаковыми каналами. Размеры кадров должны совпадать. Каждый PNG до 8 МиБ, до 4096 пикселей по стороне и до 8 млн пикселей.

Поле `prediction` равно длине `boxes`. Каждая рамка содержит x0, y0, x1, y1 в пикселях исходного кадра. Начало координат в левом верхнем углу. Правая и нижняя границы исключены. Ответ также включает model_version и latency_ms. Время измеряется от начала обработки байтов до получения рамок, без записи в БД.

Ошибки 400 означают неверный формат или несовпадение размеров, 401 — ошибку авторизации, 404 — неизвестный ID модели, 413 — превышение лимита размера файла, 422 — отсутствие обязательного поля или неверный тип данных.

## Происхождение весов

Воспроизведён запуск [ML.ipynb](../../../Robotic%20perception/ML.ipynb) с seed 2026 на 70 обучающих сценах, без аугментаций, 20 эпох, batch 10. Для повторного экспорта из каталога ноутбука после обучения выполните

```python
torch.save(
    seed_models[2026].state_dict(), "../anomaly_detection_service/app/ml/wisdom.pt"
)
```

Версия `wisdom-cp3-2026` использует RGB-D 320 × 240, нормализацию в диапазон от −1 до 1, порог 0,90, открытие и закрытие ядром 3 × 3, связность 8 и минимум 10 пикселей. На 300 тестовых сценах при IoU ≥ 0,5 в масштабе сети было 446 TP, 383 FP, 988 FN. При пересчёте рамок наружу до целых пикселей исходного кадра получено 447 TP, 382 FP, 987 FN. Разница в одном совпадении не свидетельствует об улучшении модели.
