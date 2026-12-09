"""Class-agnostic localisation metrics for checkpoint 3.

Boxes use ``(x0, y0, x1, y1)`` with exclusive right/bottom endpoints.
Matching maximises the number of one-to-one pairs above the IoU threshold;
it does not optimise the sum of IoUs and does not compute AP/mAP.
"""

from __future__ import annotations

import cv2
import numpy as np


def _boxes(value) -> np.ndarray:
    result = np.asarray(value, dtype=np.float64)
    if result.size == 0:
        return result.reshape(0, 4)
    if result.ndim != 2 or result.shape[1] != 4:
        raise ValueError("Boxes must have shape (N, 4).")
    if not np.isfinite(result).all():
        raise ValueError("Box coordinates must be finite.")
    if np.any(result[:, 2:] < result[:, :2]):
        raise ValueError("Box endpoints must satisfy x1 >= x0 and y1 >= y0.")
    return result


def components(prob, threshold: float, min_area: int = 10) -> np.ndarray:
    """Convert an H×W probability map to component bounding boxes.

    Apply ``prob >= threshold``, then 3×3 opening followed by closing.
    Keep 8-connected components with at least ``min_area`` pixels *after*
    morphology. Return an empty (0, 4) array if none survives. A connected
    component may merge touching physical objects: these are proposals,
    not instance-segmentation predictions.
    """
    probability = np.asarray(prob)
    if probability.ndim != 2 or not all(probability.shape):
        raise ValueError("prob must be a non-empty H×W array.")
    if not np.isfinite(probability).all():
        raise ValueError("prob must contain finite values.")
    if np.any((probability < 0) | (probability > 1)):
        raise ValueError("prob values must lie in [0, 1].")
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("threshold must lie in [0, 1].")
    if not isinstance(min_area, (int, np.integer)) or min_area < 1:
        raise ValueError("min_area must be a positive integer.")

    foreground = (probability >= threshold).astype(np.uint8)
    kernel = np.ones((3, 3), dtype=np.uint8)
    foreground = cv2.morphologyEx(foreground, cv2.MORPH_OPEN, kernel)
    foreground = cv2.morphologyEx(foreground, cv2.MORPH_CLOSE, kernel)
    _, _, stats, _ = cv2.connectedComponentsWithStats(foreground, connectivity=8)
    return np.asarray(
        [[x, y, x + width, y + height]
         for x, y, width, height, area in stats[1:] if area >= min_area],
        dtype=np.float32,
    ).reshape(-1, 4)


def box_iou(pred, truth) -> np.ndarray:
    """Return the P×T IoU matrix, including empty inputs and zero-area boxes."""
    prediction = _boxes(pred)
    target = _boxes(truth)
    low = np.maximum(prediction[:, None, :2], target[None, :, :2])
    high = np.minimum(prediction[:, None, 2:], target[None, :, 2:])
    intersection = np.maximum(high - low, 0).prod(axis=2)
    prediction_area = (prediction[:, 2:] - prediction[:, :2]).prod(axis=1)
    target_area = (target[:, 2:] - target[:, :2]).prod(axis=1)
    union = prediction_area[:, None] + target_area[None, :] - intersection
    return np.divide(intersection, union, out=np.zeros_like(intersection), where=union > 0)


def match_boxes(pred, truth, iou_threshold: float = 0.5) -> list[tuple[int, int]]:
    """Maximum-cardinality one-to-one IoU matching, sorted by prediction ID.

    Augmenting paths can reassign earlier matches, unlike greedy matching.
    Equal-IoU choices are resolved by input order for reproducible examples.
    """
    if not np.isfinite(iou_threshold) or not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must lie in (0, 1].")
    iou = box_iou(pred, truth)
    adjacent = [
        [int(target_id) for target_id in np.argsort(-row, kind="stable")
         if row[target_id] >= iou_threshold]
        for row in iou
    ]
    target_to_prediction: dict[int, int] = {}

    def augment(prediction_id: int, visited: set[int]) -> bool:
        for target_id in adjacent[prediction_id]:
            if target_id in visited:
                continue
            visited.add(target_id)
            if target_id not in target_to_prediction or augment(
                target_to_prediction[target_id], visited
            ):
                target_to_prediction[target_id] = prediction_id
                return True
        return False

    for prediction_id in range(len(adjacent)):
        augment(prediction_id, set())
    return sorted((prediction_id, target_id)
                  for target_id, prediction_id in target_to_prediction.items())


def evaluate(pred_boxes, gt_boxes, iou_threshold: float = 0.5) -> dict:
    """Micro-average localisation counts and metrics over aligned frames.

    ``pred_boxes`` and ``gt_boxes`` are equally sized sequences, each entry
    an (N, 4) box array. ``frames`` retains match pairs and unmatched box
    indices for error visualisation. No-prediction precision and no-target
    recall are defined as zero; an all-empty evaluation has F1 zero.
    """
    predictions, targets = list(pred_boxes), list(gt_boxes)
    if len(predictions) != len(targets):
        raise ValueError("Prediction and GT sequences must have the same number of frames.")
    # Validate even when there are no frames.
    if not np.isfinite(iou_threshold) or not 0 < iou_threshold <= 1:
        raise ValueError("iou_threshold must lie in (0, 1].")

    frames = []
    tp = fp = fn = 0
    for index, (prediction, target) in enumerate(zip(predictions, targets)):
        prediction, target = _boxes(prediction), _boxes(target)
        matches = match_boxes(prediction, target, iou_threshold)
        matched_predictions = {pair[0] for pair in matches}
        matched_targets = {pair[1] for pair in matches}
        frame_tp = len(matches)
        frame_fp, frame_fn = len(prediction) - frame_tp, len(target) - frame_tp
        frames.append({
            "frame_index": index,
            "tp": frame_tp, "fp": frame_fp, "fn": frame_fn,
            "matches": matches,
            "unmatched_pred": [i for i in range(len(prediction)) if i not in matched_predictions],
            "unmatched_true": [i for i in range(len(target)) if i not in matched_targets],
        })
        tp += frame_tp
        fp += frame_fp
        fn += frame_fn

    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
        "frames": frames,
    }
