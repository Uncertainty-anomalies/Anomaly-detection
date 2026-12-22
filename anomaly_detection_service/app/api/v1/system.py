from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.ml.loader import VERSION, is_model_loaded
from app.schemas.system import HealthResponse, InfoResponse


router = APIRouter(tags=["System"])


@router.get("/info")
def info() -> InfoResponse:
    settings = get_settings()

    return InfoResponse(
        name=settings.app_name,
        version=settings.app_version,
        description="Object detection on RGB-D images",
        model="Tiny U-Net",
        model_version=VERSION,
    )


@router.get("/health", responses={503: {"model": HealthResponse}})
def health(
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        database_ready = True
    except SQLAlchemyError:
        database_ready = False

    model_ready = is_model_loaded()
    ready = database_ready and model_ready

    if not ready:
        response.status_code = 503

    return HealthResponse(
        status="ok" if ready else "unavailable",
        database_ready=database_ready,
        model_ready=model_ready,
    )