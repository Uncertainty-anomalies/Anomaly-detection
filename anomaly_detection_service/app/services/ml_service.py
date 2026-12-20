from time import perf_counter

from app.models.model_version import ModelVersion
from app.models.prediction_history import PredictionHistory
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ml.inference import predict
from app.ml.loader import VERSION, WEIGHTS
from app.schemas.prediction import ModelInfo, PredictionResponse


def register_model(db: Session) -> ModelVersion:
    """Регистрируем единственную поставляемую версию. В БД версия уникальна."""
    query = select(ModelVersion).where(ModelVersion.version == VERSION)
    current = db.scalar(query)
    if current is not None:
        return current
    current = ModelVersion(
        name="WISDOM-Real",
        architecture="Tiny U-Net",
        version=VERSION,
        path=f"app/ml/{WEIGHTS.name}",
    )
    db.add(current)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # Другой процесс мог первым зарегистрировать ту же версию.
        existing = db.scalar(query)
        if existing is None:
            raise
        return existing
    return current


def list_models(db: Session) -> list[ModelInfo]:
    return [ModelInfo.model_validate(register_model(db))]


def run_prediction(
    db: Session, *, file: bytes, depth: bytes, user_id: int, model_id: int | None = None
) -> PredictionResponse:
    model = register_model(db)
    if model_id is not None and model.id != model_id:
        raise LookupError("Версия модели недоступна.")
    start = perf_counter()
    frame, boxes = predict(file, depth)
    response = PredictionResponse(
        model_version=model.version,
        prediction=len(boxes),
        boxes=boxes,
        latency_ms=round((perf_counter() - start) * 1000, 3),
    )
    db.add(
        PredictionHistory(
            model_id=model.id,
            user_id=user_id,
            input_data=frame.model_dump(),
            output_data=response.model_dump(),
        )
    )
    db.commit()
    return response
