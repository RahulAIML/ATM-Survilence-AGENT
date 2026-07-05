"""Deterministic scene classification from detection composition.

Gives agents a cheap, always-available scene label; the Reasoning Agent
refines it with visual context when Gemini is available.
"""

from __future__ import annotations

from app.cv.yolo_detector import VEHICLE_CLASSES


def classify_scene(detections: list[dict]) -> str:
    classes = [d["class"] for d in detections]
    persons = classes.count("person")
    vehicles = sum(1 for c in classes if c in VEHICLE_CLASSES)
    bags = sum(1 for c in classes if c in {"backpack", "suitcase", "handbag"})

    if persons == 0 and vehicles == 0:
        return "empty or static scene"
    if persons >= 8:
        return f"crowded area ({persons} people visible)"
    if vehicles >= 3 and persons <= 2:
        return f"vehicle-dominated scene ({vehicles} vehicles)"
    if persons >= 1 and bags >= 1:
        return f"scene with {persons} person(s) carrying/near luggage"
    if persons >= 3:
        return f"moderately busy area ({persons} people)"
    if persons >= 1:
        return f"low-activity scene ({persons} person(s))"
    return "general outdoor/indoor scene"
