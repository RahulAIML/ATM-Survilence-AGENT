"""Frame annotation: bounding boxes, track IDs, zone overlays, threat banner."""

from __future__ import annotations

import cv2
import numpy as np

LEVEL_COLORS = {
    "LOW": (75, 215, 50),        # green (BGR)
    "MEDIUM": (10, 214, 255),    # yellow
    "HIGH": (0, 120, 255),       # orange
    "CRITICAL": (48, 59, 255),   # red
}
ALERT_CLASSES = {"fire", "smoke", "knife", "gun", "weapon", "person_fallen", "scissors"}


def annotate_frame(
    frame: np.ndarray,
    detections: list[dict],
    zones: list[dict] | None = None,
    threat_level: str = "LOW",
    threat_score: float = 0.0,
) -> np.ndarray:
    out = frame.copy()
    h, w = out.shape[:2]

    if zones:
        for zone in zones:
            pts = np.array(
                [[int(x * w), int(y * h)] for x, y in zone.get("polygon", [])], dtype=np.int32
            )
            if len(pts) >= 3:
                overlay = out.copy()
                cv2.fillPoly(overlay, [pts], (48, 59, 255))
                out = cv2.addWeighted(overlay, 0.15, out, 0.85, 0)
                cv2.polylines(out, [pts], True, (48, 59, 255), 2)
                cv2.putText(out, zone.get("name", "zone"), tuple(pts[0]),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (48, 59, 255), 1)

    for det in detections:
        x1, y1, x2, y2 = (int(v) for v in det["bbox"])
        alert = det["class"] in ALERT_CLASSES
        color = (48, 59, 255) if alert else (200, 200, 200)
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
        label = det["class"]
        if det.get("track_id") is not None:
            label += f" #{det['track_id']}"
        label += f" {det['confidence']:.2f}"
        cv2.putText(out, label, (x1, max(12, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

    banner_color = LEVEL_COLORS.get(threat_level, (200, 200, 200))
    cv2.rectangle(out, (0, 0), (w, 28), (20, 20, 20), -1)
    cv2.putText(out, f"AwareX  |  THREAT: {threat_level}  ({threat_score:.0f})",
                (10, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, banner_color, 2, cv2.LINE_AA)
    return out


def encode_jpeg(frame: np.ndarray, quality: int = 80) -> bytes:
    ok, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return buffer.tobytes() if ok else b""
