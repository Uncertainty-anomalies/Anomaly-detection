"""Small foreground segmentation network for the WISDOM-Real benchmark."""

import cv2
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


def conv_block(in_channels, out_channels):
    layers = []
    for channels in (in_channels, out_channels):
        layers.extend([
            nn.Conv2d(channels, out_channels, 3, padding=1, bias=False),
            nn.GroupNorm(4, out_channels),
            nn.ReLU(inplace=True),
        ])
    return nn.Sequential(*layers)


class TinyUNet(nn.Module):
    """Two downsampling levels with skip connections and one foreground logit."""

    def __init__(self):
        super().__init__()
        self.enc1 = conv_block(4, 12)
        self.enc2 = conv_block(12, 24)
        self.bridge = conv_block(24, 48)
        self.dec2 = conv_block(72, 24)
        self.dec1 = conv_block(36, 12)
        self.out = nn.Conv2d(12, 1, 1)

    def forward(self, x):
        early = self.enc1(x)
        late = self.enc2(F.max_pool2d(early, 2))
        middle = self.bridge(F.max_pool2d(late, 2))
        up = self.dec2(torch.cat((F.interpolate(middle, scale_factor=2, mode="nearest"), late), dim=1))
        up = self.dec1(torch.cat((F.interpolate(up, scale_factor=2, mode="nearest"), early), dim=1))
        return self.out(up)[:, 0]


def augment(frame, mask, operations, rng):
    """Geometric transforms share parameters across RGB, depth and the mask."""
    if "flip" in operations and rng.random() < 0.5:
        frame, mask = frame[:, ::-1], mask[:, ::-1]
    if "brightness" in operations and rng.random() < 0.5:
        frame = frame.copy()
        gain = rng.uniform(0.92, 1.08)
        frame[..., :3] = np.clip(frame[..., :3] * gain, 0, 1)
    if "crop" in operations and rng.random() < 0.5:
        h, w = mask.shape
        scale = rng.uniform(0.90, 1.0)
        ch, cw = round(h * scale), round(w * scale)
        y, x = rng.integers(0, h - ch + 1), rng.integers(0, w - cw + 1)
        frame = cv2.resize(frame[y:y+ch, x:x+cw], (w, h), interpolation=cv2.INTER_LINEAR)
        mask = cv2.resize(mask[y:y+ch, x:x+cw], (w, h), interpolation=cv2.INTER_NEAREST)
    return frame, mask


def input_tensor(frames, device):
    tensor = torch.from_numpy(np.ascontiguousarray(frames)).to(device)
    return tensor.permute(0, 3, 1, 2).contiguous(memory_format=torch.channels_last) * 2 - 1


def fit_network(frames, masks, *, seed, epochs, batch_size, device, operations=(), samples_per_epoch=None):
    torch.manual_seed(seed)
    if torch.device(device).type == "cuda":
        torch.cuda.manual_seed_all(seed)
    order_rng = np.random.default_rng(seed)
    aug_rng = np.random.default_rng(seed + 1000)
    model = TinyUNet().to(device=device, memory_format=torch.channels_last)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002)
    history = []
    draws = len(frames) if samples_per_epoch is None else samples_per_epoch
    repeats = (draws + len(frames) - 1) // len(frames)
    for _ in range(epochs):
        losses = []
        order = np.concatenate([order_rng.permutation(len(frames)) for _ in range(repeats)])[:draws]
        for start in range(0, len(order), batch_size):
            ids = order[start:start + batch_size]
            batch, labels = zip(*(augment(frames[i], masks[i], operations, aug_rng) for i in ids))
            x = input_tensor(np.stack(batch), device)
            target = torch.from_numpy(np.stack(labels) > 0).to(device=device, dtype=torch.float32)
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            prob = logits.sigmoid()
            intersect = (prob * target).sum(dim=(1, 2))
            overlap = (2 * intersect + 1) / (prob.sum(dim=(1, 2)) + target.sum(dim=(1, 2)) + 1)
            loss = F.binary_cross_entropy_with_logits(logits, target) + (1 - overlap).mean()
            loss.backward()
            optimizer.step()
            losses.append(loss.detach())
        history.append(torch.stack(losses).mean().item())
    return model.eval(), history


@torch.inference_mode()
def predict_network(model, frames, *, device, batch_size=16):
    return np.concatenate([
        model(input_tensor(frames[start:start + batch_size], device)).sigmoid().cpu().numpy()
        for start in range(0, len(frames), batch_size)
    ])
