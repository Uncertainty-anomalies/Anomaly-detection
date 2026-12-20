from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ModelInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    architecture: str
    version: str


class ModelListResponse(BaseModel):
    items: list[ModelInfo]


class FrameInfo(BaseModel):
    width: int
    height: int


class Box(BaseModel):
    """Пиксели исходного кадра. Правая и нижняя границы исключены."""

    x0: int
    y0: int
    x1: int
    y1: int


class PredictionResponse(BaseModel):
    model_version: str
    prediction: int = Field(ge=0, description="Число обнаруженных областей")
    boxes: list[Box]
    latency_ms: float = Field(
        ge=0, description="Декодирование, инференс и выделение рамок, мс"
    )


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    model_id: int | None
    input_data: FrameInfo
    output_data: PredictionResponse
    created_at: datetime


class HistoryListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItem]
