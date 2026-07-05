"""Privacy module: blur faces before frames are stored or sent to cloud LLMs."""

from __future__ import annotations

import logging

import cv2
import numpy as np

logger = logging.getLogger(__name__)

_face_cascade = None


def _get_cascade():
    global _face_cascade
    if _face_cascade is None:
        if not hasattr(cv2, "CascadeClassifier"):
            return None  # OpenCV build without objdetect — degrade gracefully
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _face_cascade = cv2.CascadeClassifier(path)
    return _face_cascade


def blur_faces(frame: np.ndarray) -> np.ndarray:
    """Return a copy of the frame with detected faces Gaussian-blurred."""
    cascade = _get_cascade()
    if cascade is None:
        return frame
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=5, minSize=(24, 24))
    if len(faces) == 0:
        return frame
    out = frame.copy()
    for (x, y, w, h) in faces:
        roi = out[y : y + h, x : x + w]
        k = max(15, (w // 3) | 1)  # kernel scales with face size, must be odd
        out[y : y + h, x : x + w] = cv2.GaussianBlur(roi, (k, k), 0)
    return out
