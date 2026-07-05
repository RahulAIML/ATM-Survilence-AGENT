"""Specialized detectors: fire/smoke/weapon.

Two tiers:
1. Custom YOLO weights (FIRE_WEIGHTS / WEAPON_WEIGHTS env vars) — preferred.
2. Heuristic fallbacks (HSV fire-color analysis) so the capability exists
   out of the box without extra model downloads.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings
from app.cv.registry import Detector, DetectionDict

logger = logging.getLogger(__name__)


class CustomYoloDetector(Detector):
    """Wraps any custom-trained YOLO weights file (fire, smoke, weapons...)."""

    def __init__(self, name: str, weights_path: str) -> None:
        self.name = name
        self._weights_path = weights_path
        self._model = None
        self._lock = threading.Lock()
        self._load_error = False

    def is_available(self) -> bool:
        if not self._weights_path or not Path(self._weights_path).exists():
            return False
        try:
            import ultralytics  # noqa: F401

            return True
        except ImportError:
            return False

    def detect(self, frame: np.ndarray) -> list[DetectionDict]:
        if self._model is None and not self._load_error:
            try:
                from ultralytics import YOLO

                self._model = YOLO(self._weights_path)
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to load %s weights: %s", self.name, exc)
                self._load_error = True
        if self._model is None:
            return []
        with self._lock:
            results = self._model(frame, conf=settings.DETECTION_CONFIDENCE, verbose=False)
        result = results[0]
        out: list[DetectionDict] = []
        if result.boxes is None:
            return out
        for box in result.boxes:
            out.append(
                {
                    "class": result.names[int(box.cls[0])],
                    "confidence": float(box.conf[0]),
                    "bbox": [float(v) for v in box.xyxy[0].tolist()],
                    "track_id": None,
                    "source": self.name,
                }
            )
        return out


class FireHeuristicDetector(Detector):
    """HSV color-space fire detection fallback.

    Flags large connected regions of saturated orange/red pixels. Conservative
    thresholds keep false positives low; a custom model supersedes this when
    FIRE_WEIGHTS is configured.
    """

    name = "fire_heuristic"

    # Fire hues: 0-35 (red-orange-yellow), high saturation and brightness
    LOWER = np.array([0, 120, 180], dtype=np.uint8)
    UPPER = np.array([35, 255, 255], dtype=np.uint8)
    MIN_AREA_FRACTION = 0.005  # region must cover >=0.5% of the frame

    def detect(self, frame: np.ndarray) -> list[DetectionDict]:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, self.LOWER, self.UPPER)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        frame_area = frame.shape[0] * frame.shape[1]
        detections: list[DetectionDict] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area / frame_area < self.MIN_AREA_FRACTION:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            confidence = min(0.4 + (area / frame_area) * 4, 0.75)  # capped: heuristic, not a model
            detections.append(
                {
                    "class": "fire",
                    "confidence": round(confidence, 3),
                    "bbox": [float(x), float(y), float(x + w), float(y + h)],
                    "track_id": None,
                    "source": self.name,
                }
            )
        return detections


# Weapon-related COCO classes surfaced by the base YOLO model
WEAPON_PROXY_CLASSES = {"knife", "scissors", "baseball bat"}
