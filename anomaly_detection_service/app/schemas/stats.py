from pydantic import BaseModel


class RouteStats(BaseModel):
    path: str
    calls: int
    p50_ms: float | None = None
    p95_ms: float | None = None
    p99_ms: float | None = None


class StatsResponse(BaseModel):
    total_calls: int
    routes: list[RouteStats]