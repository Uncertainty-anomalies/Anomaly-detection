from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.prediction_history import PredictionHistory
from app.models.user import User

router = APIRouter(tags=["History"])

DB = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.delete(
    "/history",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить историю предсказаний текущего пользователя",
    responses={401: {"description": "Требуется действующий JWT"}},
)
def delete_history(db: DB, current_user: CurrentUser) -> None:
    """Удаляет все записи PredictionHistory, принадлежащие текущему пользователю"""
    db.execute(
        delete(PredictionHistory).where(PredictionHistory.user_id == current_user.id)
    )
    db.commit()