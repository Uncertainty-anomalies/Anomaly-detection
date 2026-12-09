"""Train-only pixel logistic regression for the WISDOM-Real comparison.

Inputs are NHWC float arrays in [0, 1]: RGB followed by encoded PNG depth.
Instance IDs are converted to binary foreground; this model does not classify
products or estimate novelty. Instance conversion is performed by the caller.
"""

import cv2
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


FEATURE_NAMES = (
    "red", "green", "blue", "chroma",
    "red_share", "green_share", "blue_share",
    "gray_local_difference", "encoded_depth", "depth_minus_border_median",
    "depth_local_difference", "depth_gradient_x", "depth_gradient_y",
    "x_position", "y_position",
)


def _validate_frames(frames):
    frames = np.asarray(frames, dtype=np.float32)
    if frames.ndim != 4 or frames.shape[-1] != 4:
        raise ValueError("Expected frames of shape (N, H, W, 4): RGB + encoded depth.")
    if min(frames.shape[1:3]) < 3:
        raise ValueError("Images must have at least three rows and columns.")
    if not np.isfinite(frames).all() or (frames.size and (frames.min() < 0 or frames.max() > 1)):
        raise ValueError("Frame values must be finite and scaled to [0, 1].")
    return frames


def _pixel_features(frame):
    """Use only the current frame; no target or test-set statistics enter here."""
    rgb, depth = frame[..., :3], frame[..., 3]
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    rgb_total = rgb.sum(axis=-1) + np.float32(1e-6)
    chroma = rgb.max(axis=-1) - rgb.min(axis=-1)
    gray_local = gray - cv2.GaussianBlur(gray, (0, 0), sigmaX=3)
    depth_local = depth - cv2.GaussianBlur(depth, (0, 0), sigmaX=3)
    dx = cv2.Sobel(depth, cv2.CV_32F, 1, 0, ksize=3) / 8
    dy = cv2.Sobel(depth, cv2.CV_32F, 0, 1, ksize=3) / 8
    height, width = depth.shape
    border = np.zeros((height, width), dtype=bool)
    by, bx = max(1, height // 10), max(1, width // 10)
    border[:by] = border[-by:] = True
    border[:, :bx] = border[:, -bx:] = True
    depth_centered = depth - np.median(depth[border])
    y = np.broadcast_to(np.linspace(-1, 1, height, dtype=np.float32)[:, None], depth.shape)
    x = np.broadcast_to(np.linspace(-1, 1, width, dtype=np.float32)[None, :], depth.shape)
    channels = [
        rgb[..., 0], rgb[..., 1], rgb[..., 2], chroma,
        rgb[..., 0] / rgb_total, rgb[..., 1] / rgb_total, rgb[..., 2] / rgb_total,
        gray_local, depth, depth_centered, depth_local, dx, dy, x, y,
    ]
    return np.stack(channels, axis=-1).reshape(-1, len(FEATURE_NAMES)).astype(np.float32)


def fit_classical(frames, masks, seed=2026):
    """Fit on uniformly sampled training pixels and return ``predict(frames)``.

    At most 4,096 pixels per training frame are sampled without replacement.
    Uniform sampling preserves foreground/background prevalence rather than
    changing the class prior by balancing pixels. Scaler and regression see
    training pixels only. Pixel dependence makes training sample count different
    from the number of independent scenes.
    """
    frames = _validate_frames(frames)
    masks = np.asarray(masks)
    if masks.shape != frames.shape[:3] or len(frames) == 0:
        raise ValueError("Expected non-empty masks of shape (N, H, W) matching frames.")
    if not np.issubdtype(masks.dtype, np.integer) or np.any(masks < 0):
        raise ValueError("Masks must contain non-negative integer instance IDs.")
    rng = np.random.default_rng(seed)
    sampled_x, sampled_y = [], []
    for frame, mask in zip(frames, masks):
        features = _pixel_features(frame)
        indices = rng.choice(len(features), size=min(4096, len(features)), replace=False)
        sampled_x.append(features[indices])
        sampled_y.append((mask.reshape(-1)[indices] > 0).astype(np.uint8))
    train_x, train_y = np.concatenate(sampled_x), np.concatenate(sampled_y)
    if len(np.unique(train_y)) != 2:
        raise ValueError("Training sample must contain both background and foreground.")
    pipeline = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=1.0, solver="lbfgs", max_iter=500, random_state=seed),
    )
    pipeline.fit(train_x, train_y)
    positive = int(np.flatnonzero(pipeline[-1].classes_ == 1)[0])

    def predict(new_frames):
        new_frames = _validate_frames(new_frames)
        probabilities = np.empty(new_frames.shape[:3], dtype=np.float32)
        # Process one frame at a time instead of retaining the entire feature set.
        for index, frame in enumerate(new_frames):
            probabilities[index] = pipeline.predict_proba(_pixel_features(frame))[:, positive].reshape(frame.shape[:2])
        return probabilities

    # Exposed for a compact, reproducible coefficient interpretation in notebook.
    predict.pipeline = pipeline
    predict.feature_names = FEATURE_NAMES
    predict.training_pixels = int(len(train_y))
    predict.training_foreground_fraction = float(train_y.mean())
    return predict
