"""Unit tests for the explainable threat engine."""

import time

from app.threat.engine import ThreatEngine


def make_event(event_type: str, age: float = 0.0, confidence: float = 1.0) -> dict:
    return {
        "event_type": event_type,
        "description": f"test {event_type}",
        "timestamp": time.time() - age,
        "meta": {"confidence": confidence},
    }


def test_no_events_is_low():
    engine = ThreatEngine()
    result = engine.evaluate([])
    assert result["score"] == 0.0
    assert result["level"] == "LOW"
    assert result["contributions"] == []


def test_weapon_alone_is_high():
    engine = ThreatEngine()
    result = engine.evaluate([make_event("weapon_detected")])
    assert result["score"] >= 40
    assert result["level"] in {"HIGH", "CRITICAL"}


def test_score_decays_over_time():
    engine = ThreatEngine()
    fresh = engine.evaluate([make_event("fire_detected", age=0)])["score"]
    old = engine.evaluate([make_event("fire_detected", age=300)])["score"]
    assert old < fresh


def test_multiple_events_accumulate_and_cap():
    engine = ThreatEngine()
    events = [make_event(t) for t in
              ("weapon_detected", "fire_detected", "possible_fight", "abandoned_object")]
    result = engine.evaluate(events)
    assert result["level"] == "CRITICAL"
    assert result["score"] <= engine.config["max_score"]


def test_contributions_are_explainable():
    engine = ThreatEngine()
    result = engine.evaluate([make_event("loitering"), make_event("running")])
    types = {c["event_type"] for c in result["contributions"]}
    assert types == {"loitering", "running"}
    explanation = engine.explain(result)
    assert "loitering" in explanation


def test_config_update_changes_weights():
    engine = ThreatEngine()
    engine.update_config({"weights": {"loitering": 90.0}})
    result = engine.evaluate([make_event("loitering")])
    assert result["level"] == "CRITICAL"
