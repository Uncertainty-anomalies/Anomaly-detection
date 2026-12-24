from fastapi import FastAPI

from app.api.v1.auth import router as auth_router
from app.api.v1.history import router as history_router
from app.api.v1.models import router as models_router
from app.api.v1.stats import router as stats_router
from app.api.v1.system import router as system_router
from app.core.config import get_settings
from app.middleware.stats import StatsMiddleware

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)

app.add_middleware(StatsMiddleware)

app.include_router(system_router)
app.include_router(auth_router)
app.include_router(history_router)
app.include_router(stats_router)
app.include_router(models_router)