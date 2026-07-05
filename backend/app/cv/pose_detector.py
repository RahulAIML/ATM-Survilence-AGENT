"""YOLOv8-pose detector: keypoints + fall detection from body geometry."""

from __future__ import annotations

import logging
import threading

import numpy as np

from app.core.config import settings
from app.cv.registry import Detector, DetectionDict

logger = logging.getLogger(__name__)

# COCO keypoint indices
NOSE, L_SHOULDER, R_SHOULDER, L_HIP, R_HIP, L_ANKLE, R_ANKLE = 0, 5, 6, 11, 12, 15, 16


def _is_fallen(keypoints: np.ndarray, bbox: list[float]) -> bool:
    """Heuristic fall check: body axis near-horizontal or wide flat bounding box.

    keypoints: (17, 3) array of [x, y, conf].
    """
    x1, y1, x2, y2 = bbox
    w, h = x2 - x1, y2 - y1
    if h > 0 and w / h > 1.4:  # lying-down aspect ratio
        return True
    try:
        shoulders = keypoints[[L_SHOULDER, R_SHOULDER]]
        hips = keypoints[[L_HIP, R_HIP]]
        if min(shoulders[:, 2].min(), hips[:, 2].min()) < 0.3:
            return False
        mid_sh = shoulders[:, :2].mean(axis=0)
        mid_hip = hips[:, :2].mean(axis=0)
        dx, dy = abs(mid_hip[0] - mid_sh[0]), abs(mid_hip[1] - mid_sh[1])
        # Torso closer to horizontal than vertical
        return dx > dy * 1.2
    except (IndexError, ValueError):
        return False


class PoseDetector(Detector):
    """Reports 'person_pose' detections and 'fall' events when a person is down."""

    name = "pose"

    def __init__(self) -> None:
        self._model = None
        self._lock = threading.Lock()
        self._load_error = False

    def is_available(self) -> bool:
        try:
            import ultralytics  # noqa: F401

            return True
        except ImportError:
            return False

    def _ensure_model(self):
        if self._model is None and not self._load_error:
            try:
                from ultralytics import YOLO

                self._model = YOLO(settings.YOLO_POSE_WEIGHTS)
            except Exception as exc:  # noqa: BLE001
                logger.error("Failed to load pose weights: %s", exc)
                self._load_error = True
        return self._model

    def detect(self, frame: np.ndarray) -> list[DetectionDict]:
        model = self._ensure_model()
        if model is None:
            return []
        with self._lock:
            results = model(frame, conf=settings.DETECTION_CONFIDENCE, verbose=False)
        result = results[0]
        detections: list[DetectionDict] = []
        if result.boxes is None or result.keypoints is None:
            return detections
        kpts_all = result.keypoints.data.cpu().numpy() if hasattr(result.keypoints.data, "cpu") else np.asarray(result.keypoints.data)
        for i, box in enumerate(result.boxes):
            bbox = [float(v) for v in box.xyxy[0].tolist()]
            conf = float(box.conf[0])
            fallen = i < len(kpts_all) and _is_fallen(kpts_all[i], bbox)
            detections.append(
                {
                    "class": "person_fallen" if fallen else "person_pose",
                    "confidence": conf,
                    "bbox": bbox,
                    "track_id": None,
                    "source": self.name,
                }
            )
        return detections
