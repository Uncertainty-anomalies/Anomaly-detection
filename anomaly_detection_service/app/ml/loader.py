"""Модель чекпойнта 3 для запуска на CPU."""

import pickle
from functools import lru_cache
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

VERSION = "wisdom-cp3-2026"
WEIGHTS = Path(__file__).with_name("wisdom.pt")


def conv_block(in_channels: int, out_channels: int) -> nn.Sequential:
    layers = []
    for channels in (in_channels, out_channels):
        layers.extend(
            [
                nn.Conv2d(channels, out_channels, 3, padding=1, bias=False),
                nn.GroupNorm(4, out_channels),
                nn.ReLU(inplace=True),
            ]
        )
    return nn.Sequential(*layers)


class TinyUNet(nn.Module):
    """Two downsampling levels with skip connections and one foreground logit."""

    def __init__(self) -> None:
        super().__init__()
        self.enc1 = conv_block(4, 12)
        self.enc2 = conv_block(12, 24)
        self.bridge = conv_block(24, 48)
        self.dec2 = conv_block(72, 24)
        self.dec1 = conv_block(36, 12)
        self.out = nn.Conv2d(12, 1, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        early = self.enc1(x)
        late = self.enc2(F.max_pool2d(early, 2))
        middle = self.bridge(F.max_pool2d(late, 2))
        up = self.dec2(
            torch.cat(
                (F.interpolate(middle, scale_factor=2, mode="nearest"), late), dim=1
            )
        )
        up = self.dec1(
            torch.cat((F.interpolate(up, scale_factor=2, mode="nearest"), early), dim=1)
        )
        result: torch.Tensor = self.out(up)[:, 0]
        return result


@lru_cache(maxsize=1)
def load_model() -> TinyUNet:
    model = TinyUNet()
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    return model.eval()


def is_model_loaded() -> bool:
    try:
        load_model()
    except (OSError, RuntimeError, ValueError, pickle.UnpicklingError, EOFError):
        return False
    return True
