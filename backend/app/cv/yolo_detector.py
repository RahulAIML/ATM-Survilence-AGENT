"""Primary YOLOv8 detector with built-in ByteTrack multi-object tracking."""

from __future__ import annotations

import logging
import threading

import numpy as np

from app.core.config import settings
from app.cv.registry import Detector, DetectionDict

logger = logging.getLogger(__name__)

# COCO classes AwareX cares most about (others are still reported)
INTEREST_CLASSES = {
    "person", "backpack", "handbag", "suitcase", "knife", "scissors",
    "car", "truck", "bus", "motorcycle", "bicycle", "cell phone", "bottle",
}
VEHICLE_CLASSES = {"car", "truck", "bus", "motorcycle", "bicycle"}


class YoloTrackDetector(Detector):
    """YOLOv8 detection + ByteTrack tracking (persistent IDs across frames)."""

    name = "yolo_track"

    def __init__(self, weights: str | None = None) -> None:
        self._weights = weights or settings.YOLO_WEIGHTS
        self._model = None
        self._lock = threading.Lock()  # ultralytics track() is not thread-safe per model
        self._load_error = False

    def _ensure_model(self):
        if self._model is None and not self._load_error:
            try:
                from ultralytics import YOLO

                self._model = YOLO(self._weights)
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to load YOLO weights %s: %s", self._weights, exc)
                self._load_error = True
        return self._model

    def is_available(self) -> bool:
        try:
            import ultralytics  # noqa: F401

            return True
        except ImportError:
            return False

    def detect(self, frame: np.ndarray) -> list[DetectionDict]:
        model = self._ensure_model()
        if model is None:
            return []
        with self._lock:
            results = model.track(
                frame,
                persist=True,
                conf=settings.DETECTION_CONFIDENCE,
                tracker="bytetrack.yaml",
                verbose=False,
            )
        result = results[0]
        detections: list[DetectionDict] = []
        if result.boxes is None:
            return detections
        for box in result.boxes:
            class_name = result.names[int(box.cls[0])]
            track_id = int(box.id[0]) if box.id is not None else None
            detections.append(
                {
                    "class": class_name,
                    "confidence": float(box.conf[0]),
                    "bbox": [float(v) for v in box.xyxy[0].tolist()],
                    "track_id": track_id,
                    "source": self.name,
                }
            )
        return detections

    def reset_tracker(self) -> None:
        """Reset track IDs (called when a camera stream restarts)."""
        with self._lock:
            self._model = None
