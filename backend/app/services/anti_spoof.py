"""Optional passive anti-spoof adapter.

It is disabled by default and monitor-only unless explicitly configured.  The
adapter intentionally does not claim liveness when no validated ONNX model is
available.
"""
from dataclasses import dataclass
from pathlib import Path
import logging

import cv2
import numpy as np
from app.core.config import settings

logger = logging.getLogger(__name__)
LIVE_CLASS_INDEX = 1
CROP_SCALE = 2.7
MODEL_CROP_NAME = "2.7_80x80_MiniFASNetV2.onnx"
MODEL_FULL_NAME = "4_0_0_80x80_MiniFASNetV1SE.onnx"


@dataclass(frozen=True)
class LivenessResult:
    available: bool
    score: float | None
    passed: bool | None
    mode: str


class AntiSpoofDetector:
    def __init__(self) -> None:
        self._nets: tuple[cv2.dnn.Net, cv2.dnn.Net] | None = None
        self._loaded_path: str | None = None

    def assess(self, frame: np.ndarray, bbox: tuple[float, float, float, float] | list[float]) -> LivenessResult:
        mode = settings.anti_spoof_mode if settings.anti_spoof_mode in {"monitor", "enforce"} else "monitor"
        if not settings.anti_spoof_enabled or not settings.anti_spoof_model_path:
            return LivenessResult(False, None, None, mode)
        path = Path(settings.anti_spoof_model_path)
        model_paths = (path / MODEL_CROP_NAME, path / MODEL_FULL_NAME)
        if not path.is_dir() or not all(model_path.is_file() for model_path in model_paths):
            return LivenessResult(False, None, None, mode)
        try:
            if self._nets is None or self._loaded_path != str(path):
                self._nets = tuple(cv2.dnn.readNetFromONNX(str(model_path)) for model_path in model_paths)
                self._loaded_path = str(path)
        except cv2.error:
            logger.exception("Cannot load anti-spoof ONNX model ensemble")
            self._nets = None
            self._loaded_path = None
            return LivenessResult(False, None, None, mode)

        crop = _scaled_crop(frame, bbox, CROP_SCALE)
        if crop.size == 0:
            return LivenessResult(True, 0.0, False, mode)
        try:
            assert self._nets is not None
            probabilities = []
            for net, image in zip(self._nets, (crop, frame), strict=True):
                # Upstream numpy ToTensor converts uint8 to float32 but deliberately
                # does not normalize to [0, 1]. BGR channel order is preserved.
                blob = cv2.dnn.blobFromImage(image, 1.0, (80, 80), swapRB=False, crop=False)
                net.setInput(blob)
                logits = np.asarray(net.forward(), dtype=np.float32).reshape(-1)
                if logits.size != 3:
                    logger.error("Unexpected anti-spoof output size: %s", logits.size)
                    return LivenessResult(False, None, None, mode)
                probabilities.append(_softmax(logits))
        except cv2.error:
            logger.exception("Anti-spoof ONNX inference failed")
            return LivenessResult(False, None, None, mode)
        score = float(np.mean(probabilities, axis=0)[LIVE_CLASS_INDEX])
        return LivenessResult(True, score, score >= settings.anti_spoof_threshold, mode)


def _scaled_crop(
    frame: np.ndarray,
    bbox: tuple[float, float, float, float] | list[float],
    scale: float,
) -> np.ndarray:
    x1, y1, x2, y2 = (float(v) for v in bbox)
    box_width = max(0.0, x2 - x1)
    box_height = max(0.0, y2 - y1)
    if box_width == 0 or box_height == 0:
        return frame[0:0, 0:0]

    frame_height, frame_width = frame.shape[:2]
    scale = min((frame_height - 1) / box_height, (frame_width - 1) / box_width, scale)
    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2
    crop_width = box_width * scale
    crop_height = box_height * scale
    left = center_x - crop_width / 2
    top = center_y - crop_height / 2
    right = center_x + crop_width / 2
    bottom = center_y + crop_height / 2
    if left < 0:
        right -= left
        left = 0
    if top < 0:
        bottom -= top
        top = 0
    if right > frame_width - 1:
        left -= right - frame_width + 1
        right = frame_width - 1
    if bottom > frame_height - 1:
        top -= bottom - frame_height + 1
        bottom = frame_height - 1
    left, top, right, bottom = int(left), int(top), int(right), int(bottom)
    return frame[top : bottom + 1, left : right + 1]


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exponentials = np.exp(shifted)
    return exponentials / exponentials.sum()


anti_spoof_detector = AntiSpoofDetector()
