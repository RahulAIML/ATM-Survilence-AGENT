"""Dynamic, explainable threat scoring engine.

Each behavior/detection event carries a configurable weight; contributions
decay exponentially over time (half-life), so the Threat Index reflects the
*current* situation while remembering the recent past. Fully explainable:
`evaluate()` returns every contribution.
"""

from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_CONFIG: dict[str, Any] = {
    "weights": {
        "weapon_detected": 60.0,
        "fire_detected": 55.0,
        "smoke_detected": 35.0,
        "possible_fight": 45.0,
        "fall_detected": 40.0,
        "abandoned_object": 35.0,
        "zone_intrusion": 30.0,
        "crowd_gathering": 20.0,
        "running": 15.0,
        "loitering": 12.0,
        "object_entered": 0.0,
        "object_left": 0.0,
    },
    "decay_half_life_seconds": 90.0,
    "level_thresholds": {"MEDIUM": 15.0, "HIGH": 40.0, "CRITICAL": 70.0},
    "max_score": 100.0,
}


class ThreatEngine:
    def __init__(self, config_path: str | None = None) -> None:
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self) -> dict[str, Any]:
        config = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
        if self.config_path:
            path = Path(self.config_path)
            if path.exists():
                try:
                    user_cfg = json.loads(path.read_text(encoding="utf-8"))
                    config["weights"].update(user_cfg.get("weights", {}))
                    for key in ("decay_half_life_seconds", "max_score"):
                        if key in user_cfg:
                            config[key] = user_cfg[key]
                    config["level_thresholds"].update(user_cfg.get("level_thresholds", {}))
                except (json.JSONDecodeError, OSError) as exc:
                    logger.error("Invalid threat config %s: %s — using defaults", path, exc)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        return config

    def update_config(self, new_config: dict[str, Any]) -> dict[str, Any]:
        self.config["weights"].update(new_config.get("weights", {}))
        for key in ("decay_half_life_seconds", "max_score"):
            if key in new_config:
                self.config[key] = float(new_config[key])
        self.config["level_thresholds"].update(new_config.get("level_thresholds", {}))
        if self.config_path:
            Path(self.config_path).write_text(json.dumps(self.config, indent=2), encoding="utf-8")
        return self.config

    def evaluate(self, events: list[dict[str, Any]], now: float | None = None) -> dict[str, Any]:
        """Score a set of timestamped events → {score, level, contributions}."""
        now = now if now is not None else time.time()
        half_life = float(self.config["decay_half_life_seconds"])
        weights: dict[str, float] = self.config["weights"]
        contributions: list[dict[str, Any]] = []
        score = 0.0
        for event in events:
            weight = weights.get(event["event_type"], 5.0)
            if weight <= 0:
                continue
            age = max(0.0, now - event.get("timestamp", now))
            decay = math.pow(0.5, age / half_life) if half_life > 0 else 1.0
            confidence = float(event.get("meta", {}).get("confidence", 1.0))
            contribution = weight * decay * confidence
            if contribution < 0.5:
                continue
            score += contribution
            contributions.append(
                {
                    "event_type": event["event_type"],
                    "description": event.get("description", ""),
                    "base_weight": weight,
                    "age_seconds": round(age, 1),
                    "decay_factor": round(decay, 3),
                    "contribution": round(contribution, 2),
                }
            )
        score = min(score, float(self.config["max_score"]))
        contributions.sort(key=lambda c: -c["contribution"])
        return {
            "score": round(score, 2),
            "level": self.level_for(score),
            "contributions": contributions,
        }

    def level_for(self, score: float) -> str:
        thresholds = self.config["level_thresholds"]
        if score >= thresholds["CRITICAL"]:
            return "CRITICAL"
        if score >= thresholds["HIGH"]:
            return "HIGH"
        if score >= thresholds["MEDIUM"]:
            return "MEDIUM"
        return "LOW"

    def explain(self, evaluation: dict[str, Any]) -> str:
        if not evaluation["contributions"]:
            return "No threat-relevant events. Situation normal."
        lines = [f"Threat Index {evaluation['score']} → {evaluation['level']}. Contributions:"]
        for c in evaluation["contributions"][:10]:
            lines.append(
                f"- {c['event_type']} (+{c['contribution']}): weight {c['base_weight']}, "
                f"{c['age_seconds']}s old (decay ×{c['decay_factor']}) — {c['description']}"
            )
        return "\n".join(lines)


from app.core.config import settings  # noqa: E402

threat_engine = ThreatEngine(settings.THREAT_CONFIG_PATH)
