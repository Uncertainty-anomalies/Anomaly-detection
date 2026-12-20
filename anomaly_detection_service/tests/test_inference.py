import cv2
import numpy as np
import pytest

from app.ml.inference import boxes_from_map, predict
from app.ml.loader import load_model
from app.schemas.prediction import Box, FrameInfo


def png(shape: tuple[int, ...]) -> bytes:
    return cv2.imencode(".png", np.zeros(shape, np.uint8))[1].tobytes()


def test_cpu_prediction() -> None:
    rgb = png((240, 320, 3))
    depth = png((240, 320))
    assert not load_model().training
    assert load_model() is load_model()
    frame, boxes = predict(rgb, depth)
    assert frame == FrameInfo(width=320, height=240)
    assert (frame, boxes) == predict(rgb, rgb)
    assert all(0 <= b.x0 < b.x1 <= 320 and 0 <= b.y0 < b.y1 <= 240 for b in boxes)


def test_components() -> None:
    prob = np.zeros((240, 320), np.float32)
    prob[7:12, 10:20] = 0.95
    prob[20:23, 30:33] = 1
    prob[50:100, 100:200] = 0.89
    assert boxes_from_map(prob, FrameInfo(width=640, height=480)) == [
        Box(x0=20, y0=14, x1=40, y1=24)
    ]


@pytest.mark.parametrize("depth", [b"bad", png((12, 12)), png((240, 320))[:45]])
def test_bad_input(depth: bytes) -> None:
    with pytest.raises(ValueError):
        predict(png((240, 320, 3)), depth)
