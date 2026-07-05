"""Incident orchestration: runs the agent graph and executes its side effects
(persist, snapshot, notify, broadcast)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.agents.graph import AgentState, run_incident_analysis
from app.events.bus import event_bus
from app.memory.temporal import TemporalMemory
from app.notifications.service import dispatch_incident_alerts

logger = logging.getLogger(__name__)


def _persist_incident(payload: dict[str, Any]) -> dict[str, Any]:
    from app.db.base import SessionLocal
    from app.db.models import Incident, Notification

    with SessionLocal() as db:
        incident = Incident(
            camera_id=payload["camera_id"],
            summary=payload["summary"],
            threat_level=payload["threat_level"],
            threat_score=payload["threat_score"],
            threat_breakdown=payload["threat_breakdown"],
            reasoning=payload["reasoning"],
            prediction=payload["prediction"],
            recommendation=payload["recommendation"],
            scene_context=payload["scene_context"],
            detections=payload["detections"],
            agent_outputs=payload["agent_outputs"],
            sop_references=payload["sop_references"],
            snapshot_path=payload["snapshot_path"],
        )
        db.add(incident)
        db.commit()
        db.refresh(incident)
        for note in payload.get("notifications", []):
            db.add(Notification(incident_id=incident.id, **note))
        db.commit()
        return {"id": incident.id, "created_at": incident.created_at}


async def create_incident_from_pipeline(
    camera_id: int | None,
    camera_name: str,
    frame_jpeg: bytes,
    detections: list[dict],
    memory: TemporalMemory | None,
) -> dict[str, Any]:
    """Run the 11-agent workflow for a triggered incident and persist everything."""
    state: AgentState = {
        "camera_id": camera_id,
        "camera_name": camera_name,
        "frame_jpeg": frame_jpeg,
        "detections": detections,
        "memory_summary": memory.summarize() if memory else "No temporal memory (single-frame analysis).",
        "recent_events": memory.recent_events(300) if memory else [],
    }
    state = await run_incident_analysis(state)

    reasoning = state.get("reasoning", {})
    threat = state.get("threat", {"score": 0, "level": "LOW", "contributions": []})

    from app.video.pipeline import save_snapshot

    snapshot_path = await asyncio.to_thread(save_snapshot, frame_jpeg)

    payload: dict[str, Any] = {
        "camera_id": camera_id,
        "summary": str(reasoning.get("summary", "")),
        "threat_level": threat.get("level", "LOW"),
        "threat_score": float(threat.get("score", 0)),
        "threat_breakdown": threat.get("contributions", []),
        "reasoning": str(reasoning.get("reasoning", "")),
        "prediction": str(state.get("prediction", "")),
        "recommendation": str(state.get("response_plan", "")),
        "scene_context": str(state.get("scene_context", "")),
        "detections": detections,
        "agent_outputs": state.get("agent_trace", []),
        "sop_references": [{"name": s["name"], "score": s.get("score")} for s in state.get("sops", [])],
        "snapshot_path": snapshot_path,
        "notifications": [],
    }

    # Notification Agent decided the channels; execute before persisting so
    # notification records land with the incident row.
    saved_meta = await asyncio.to_thread(_persist_incident, payload)
    incident_id = saved_meta["id"]

    if state.get("should_notify"):
        notes = await dispatch_incident_alerts(
            incident_id, payload["summary"], payload["threat_level"], payload["recommendation"]
        )

        def _attach_notes() -> None:
            from app.db.base import SessionLocal
            from app.db.models import Notification

            with SessionLocal() as db:
                for note in notes:
                    db.add(Notification(incident_id=incident_id, **note))
                db.commit()

        await asyncio.to_thread(_attach_notes)

    await event_bus.broadcast({
        "type": "incident",
        "data": {
            "id": incident_id,
            "camera_id": camera_id,
            "summary": payload["summary"],
            "threat_level": payload["threat_level"],
            "threat_score": payload["threat_score"],
            "prediction": payload["prediction"],
            "recommendation": payload["recommendation"],
            "snapshot_path": snapshot_path,
            "timestamp": str(saved_meta["created_at"]),
        },
    })

    logger.info("Incident #%s created (level %s, score %.1f)", incident_id,
                payload["threat_level"], payload["threat_score"])
    payload["id"] = incident_id
    return payload
