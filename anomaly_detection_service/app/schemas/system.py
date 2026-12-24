from typing import Literal

from pydantic import BaseModel


class InfoResponse(BaseModel):
    name: str
    version: str
    description: str
    model: str
    model_version: str


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    database_ready: bool
    model_ready: bool