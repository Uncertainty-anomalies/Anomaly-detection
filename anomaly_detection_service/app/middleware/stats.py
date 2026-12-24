import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from statistics import quantiles
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class _StatsStore:
    def __init__(self) -> None:
        self.calls: dict[str, int] = defaultdict(int)
        self.durations_ms: dict[str, list[float]] = defaultdict(list)

    def record(self, path: str, elapsed_ms: float) -> None:
        self.calls[path] += 1
        self.durations_ms[path].append(elapsed_ms)

    def get_stats(self) -> dict[str, Any]:
        routes: list[dict[str, Any]] = []
        total_calls = 0
        for path, count in sorted(self.calls.items()):
            durations = self.durations_ms.get(path, [])
            total_calls += count
            routes.append(
                {
                    "path": path,
                    "calls": count,
                    "p50_ms": self._quantile(durations, 0.50),
                    "p95_ms": self._quantile(durations, 0.95),
                    "p99_ms": self._quantile(durations, 0.99),
                }
            )
        return {"total_calls": total_calls, "routes": routes}

    @staticmethod
    def _quantile(values: list[float], q: float) -> float | None:
        if not values:
            return None
        if len(values) == 1:
            return round(values[0], 3)
        cuts = quantiles(values, n=100)
        index = min(int(q * 100) - 1, len(cuts) - 1)
        return round(cuts[index], 3)


stats_store = _StatsStore()


class StatsMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        stats_store.record(request.url.path, elapsed_ms)
        return response