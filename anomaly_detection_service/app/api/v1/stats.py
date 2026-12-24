from fastapi import APIRouter

from app.middleware.stats import stats_store
from app.schemas.stats import RouteStats, StatsResponse

router = APIRouter(tags=["Stats"])


@router.get("/stats", response_model=StatsResponse, summary="Статистика вызовов API")
def get_stats() -> StatsResponse:
    data = stats_store.get_stats()
    return StatsResponse(
        total_calls=data["total_calls"],
        routes=[RouteStats(**r) for r in data["routes"]],
    )