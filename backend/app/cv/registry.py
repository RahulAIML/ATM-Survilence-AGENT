"""Modular detector registry.

Every CV capability is a Detector that consumes a BGR frame and returns a
list of detection dicts: {"class": str, "confidence": float, "bbox": [x1,y1,x2,y2],
"track_id": int|None, "source": str}. Detectors self-report availability so the
platform runs with whatever models are installed.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

DetectionDict = dict[str, Any]


class Detector(ABC):
    name: str = "base"

    @abstractmethod
    def detect(self, frame: np.ndarray) -> list[DetectionDict]:
        """Run detection on a BGR frame (synchronous; callers offload to threads)."""

    def is_available(self) -> bool:
        return True


class DetectorRegistry:
    def __init__(self) -> None:
        self._detectors: dict[str, Detector] = {}

    def register(self, detector: Detector) -> None:
        if detector.is_available():
            self._detectors[detector.name] = detector
            logger.info("Detector registered: %s", detector.name)
        else:
            logger.warning("Detector unavailable, skipped: %s", detector.name)

    def get(self, name: str) -> Detector | None:
        return self._detectors.get(name)

    def all(self) -> list[Detector]:
        return list(self._detectors.values())

    @property
    def names(self) -> list[str]:
        return list(self._detectors)


registry = DetectorRegistry()
