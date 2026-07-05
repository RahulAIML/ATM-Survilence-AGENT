"""Tests for the 11-agent workflow (runs with rule-based fallback, no LLM key)."""

import time

import pytest

from app.agents.graph import run_incident_analysis
from app.rag.knowledge_base import knowledge_base

knowledge_base.load()  # agents retrieve SOPs; app lifespan normally does this


@pytest.mark.anyio
async def test_agent_workflow_end_to_end():
    now = time.time()
    state = {
        "camera_id": 1,
        "camera_name": "Test",
        "frame_jpeg": None,
        "detections": [
            {"class": "person", "confidence": 0.9, "bbox": [0, 0, 50, 100], "track_id": 1},
            {"class": "knife", "confidence": 0.8, "bbox": [20, 40, 35, 60], "track_id": None},
        ],
        "memory_summary": "person #1 present 120s, weapon glimpsed",
        "recent_events": [
            {"event_type": "weapon_detected", "description": "knife seen",
             "timestamp": now, "meta": {"confidence": 0.8}},
            {"event_type": "loitering", "description": "person #1 loitering",
             "timestamp": now - 30, "meta": {}},
        ],
    }
    result = await run_incident_analysis(state)

    # Every agent must have left its trace
    agents_run = {t["agent"] for t in result["agent_trace"]}
    assert {"Vision Analyst", "Temporal Memory", "Context Understanding",
            "Threat Assessment", "Knowledge Retrieval", "Reasoning (Gemini)",
            "Prediction", "Response Planning", "Report Generation",
            "Notification", "Dashboard"} <= agents_run

    # Weapon + loitering must escalate beyond LOW and notify
    assert result["threat"]["level"] in {"HIGH", "CRITICAL"}
    assert result["should_notify"] is True
    assert result["should_report"] is True
    assert result["dashboard_payload"]["threat_level"] == result["threat"]["level"]
    # SOP retrieval should surface the weapon SOP
    assert any("weapon" in s["name"] for s in result["sops"])


@pytest.mark.anyio
async def test_agent_workflow_calm_scene():
    result = await run_incident_analysis({
        "camera_id": 1, "camera_name": "Test", "frame_jpeg": None,
        "detections": [], "memory_summary": "quiet", "recent_events": [],
    })
    assert result["threat"]["level"] == "LOW"
    assert result["should_notify"] is False


@pytest.fixture
def anyio_backend():
    return "asyncio"
