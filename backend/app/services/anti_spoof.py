"""Optional passive anti-spoof adapter.

It is disabled by default and monitor-only unless explicitly configured.  The
adapter intentionally does not claim liveness when no validated ONNX model is
available.
"""
from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np
from app.core.config import settings


@dataclass(frozen=True)
class LivenessResult:
    available: bool
    score: float | None
    passed: bool | None
    mode: str


class AntiSpoofDetector:
    def __init__(self) -> None:
        self._net = None
        self._loaded_path: str | None = None

    def assess(self, frame: np.ndarray, bbox: tuple[float, float, float, float] | list[float]) -> LivenessResult:
        mode = settings.anti_spoof_mode if settings.anti_spoof_mode in {"monitor", "enforce"} else "monitor"
        if not settings.anti_spoof_enabled or not settings.anti_spoof_model_path:
            return LivenessResult(False, None, None, mode)
        path = Path(settings.anti_spoof_model_path)
        if not path.is_file():
            return LivenessResult(False, None, None, mode)
        if self._net is None or self._loaded_path != str(path):
            self._net = cv2.dnn.readNetFromONNX(str(path)); self._loaded_path = str(path)
        x1, y1, x2, y2 = (int(v) for v in bbox); h, w = frame.shape[:2]
        crop = frame[max(0,y1):min(h,y2), max(0,x1):min(w,x2)]
        if crop.size == 0:
            return LivenessResult(True, 0.0, False, mode)
        blob = cv2.dnn.blobFromImage(crop, 1/255.0, (80, 80), swapRB=True, crop=False)
        self._net.setInput(blob)
        raw = float(np.asarray(self._net.forward()).reshape(-1)[-1])
        score = raw if 0 <= raw <= 1 else 1 / (1 + np.exp(-raw))
        return LivenessResult(True, score, score >= settings.anti_spoof_threshold, mode)


anti_spoof_detector = AntiSpoofDetector()
