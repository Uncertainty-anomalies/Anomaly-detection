"""Обработка пары PNG по протоколу high-res из ML.ipynb."""

from struct import unpack

import cv2
import numpy as np
import torch

from app.ml.loader import load_model
from app.schemas.prediction import Box, FrameInfo

MAX_BYTES = 8 * 1024**2
WIDTH, HEIGHT = 320, 240


def decode(data: bytes, *, depth: bool) -> np.ndarray:
    if len(data) < 33 or not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
        raise ValueError("Ожидается PNG.")
    w, h, bits, color = unpack(">IIBB", data[16:26])
    if not (1 <= w <= 4096 and 1 <= h <= 4096 and w * h <= 8_000_000):
        raise ValueError("Недопустимый размер PNG.")
    if bits != 8 or color not in ((0, 2) if depth else (2,)):
        raise ValueError(
            "Нужны RGB 8 бит и одноканальная глубина 8 бит или её RGB-копия."
        )
    try:
        image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
    except cv2.error as exc:
        raise ValueError("Ошибка декодирования PNG.") from exc
    if image is None or image.shape[:2] != (h, w):
        raise ValueError("Повреждённый PNG.")
    if depth and image.ndim == 3:
        if image.shape[2] != 3 or not (
            np.array_equal(image[:, :, 0], image[:, :, 1])
            and np.array_equal(image[:, :, 1], image[:, :, 2])
        ):
            raise ValueError("Каналы карты глубины должны совпадать.")
        image = image[:, :, 0]
    if not depth and (image.ndim != 3 or image.shape[2] != 3):
        raise ValueError("Ожидается RGB без прозрачности.")
    return image


def boxes_from_map(prob: np.ndarray, frame: FrameInfo) -> list[Box]:
    mask: np.ndarray = (prob >= 0.90).astype(np.uint8)
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    stats = cv2.connectedComponentsWithStats(mask, connectivity=8)[2]
    sx, sy = frame.width / WIDTH, frame.height / HEIGHT
    return [
        Box(
            x0=int(x * sx),
            y0=int(y * sy),
            x1=int(np.ceil((x + w) * sx)),
            y1=int(np.ceil((y + h) * sy)),
        )
        for x, y, w, h, area in stats[1:]
        if area >= 10
    ]


@torch.inference_mode()
def predict(file: bytes, depth: bytes) -> tuple[FrameInfo, list[Box]]:
    color = decode(file, depth=False)
    gray = decode(depth, depth=True)
    if color.shape[:2] != gray.shape:
        raise ValueError("Размеры RGB и карты глубины не совпадают.")
    frame = FrameInfo(width=color.shape[1], height=color.shape[0])
    rgb = cv2.cvtColor(color, cv2.COLOR_BGR2RGB)
    channels = [
        cv2.resize(im, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
        for im in (rgb, gray)
    ]
    tensor = torch.from_numpy(np.dstack(channels)).permute(2, 0, 1).unsqueeze(0)
    logits = load_model()(tensor.float() / 255 * 2 - 1)
    return frame, boxes_from_map(logits[0].sigmoid().numpy(), frame)
