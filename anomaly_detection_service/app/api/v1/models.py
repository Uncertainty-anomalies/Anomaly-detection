from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.ml.inference import MAX_BYTES
from app.models.user import User
from app.schemas.prediction import ModelListResponse, PredictionResponse
from app.services.ml_service import list_models, run_prediction

router = APIRouter(tags=["ML"])
DB = Annotated[Session, Depends(get_db)]


@router.get("/models", summary="Доступные версии детектора")
def models(db: DB) -> ModelListResponse:
    return ModelListResponse(items=list_models(db))


def read_png(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Размер одного файла превышает 8 МиБ.")
    return data


@router.post(
    "/forward",
    summary="Найти предметы на RGB-D кадре",
    responses={
        400: {"description": "Повреждённый PNG или несовместимая пара"},
        401: {"description": "Требуется действующий JWT"},
        404: {"description": "Версия модели недоступна"},
        413: {"description": "Файл больше 8 МиБ"},
    },
)
def forward(
    db: DB,
    current_user: Annotated[User, Depends(get_current_user)],
    file: Annotated[UploadFile, File(description="RGB PNG, 8 бит на канал")],
    depth: Annotated[
        UploadFile, File(description="PNG глубины WISDOM, та же сцена и размер, 8 бит")
    ],
    model_id: Annotated[int | None, Form(gt=0, description="ID из GET /models")] = None,
) -> PredictionResponse:
    """Нужен Bearer JWT. Возвращает число областей и рамки в пикселях исходного кадра.
    Соприкасающиеся предметы могут попасть в одну рамку. Класс товара не определяется.
    """
    try:
        return run_prediction(
            db,
            file=read_png(file),
            depth=read_png(depth),
            user_id=current_user.id,
            model_id=model_id,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
