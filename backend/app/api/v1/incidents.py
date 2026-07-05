"""Incident endpoints: list, detail, timeline, Q&A, PDF report, analytics."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models import Camera, Incident, TimelineEvent
from app.reports.pdf import build_incident_pdf
from app.schemas import (
    AnalyticsOut,
    AnswerOut,
    IncidentListItem,
    IncidentOut,
    IncidentQuestion,
    TimelineEventOut,
)
from app.services.search import answer_incident_question
from app.video.pipeline import pipeline_manager

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentListItem])
def list_incidents(
    db: Session = Depends(get_db),
    threat_level: str | None = Query(None),
    camera_id: int | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    query = db.query(Incident)
    if threat_level:
        query = query.filter(Incident.threat_level == threat_level.upper())
    if camera_id:
        query = query.filter(Incident.camera_id == camera_id)
    return query.order_by(Incident.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/analytics", response_model=AnalyticsOut)
def analytics(db: Session = Depends(get_db)):
    total = db.query(func.count(Incident.id)).scalar() or 0
    by_level = dict(
        db.query(Incident.threat_level, func.count(Incident.id)).group_by(Incident.threat_level).all()
    )
    cutoff_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    last_24h = db.query(func.count(Incident.id)).filter(Incident.created_at >= cutoff_24h).scalar() or 0
    events_by_type = dict(
        db.query(TimelineEvent.event_type, func.count(TimelineEvent.id))
        .group_by(TimelineEvent.event_type).all()
    )
    per_day_rows = (
        db.query(func.date(Incident.created_at), func.count(Incident.id))
        .filter(Incident.created_at >= datetime.now(timezone.utc) - timedelta(days=14))
        .group_by(func.date(Incident.created_at)).all()
    )
    top_events = sorted(events_by_type.items(), key=lambda kv: -kv[1])[:8]
    return AnalyticsOut(
        total_incidents=total,
        incidents_by_level=by_level,
        incidents_last_24h=last_24h,
        events_by_type=events_by_type,
        incidents_per_day=[{"date": str(d), "count": c} for d, c in per_day_rows],
        top_event_types=[{"event_type": e, "count": c} for e, c in top_events],
        active_cameras=len(pipeline_manager.running_ids),
    )


@router.get("/timeline", response_model=list[TimelineEventOut])
def global_timeline(
    db: Session = Depends(get_db),
    camera_id: int | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    query = db.query(TimelineEvent)
    if camera_id:
        query = query.filter(TimelineEvent.camera_id == camera_id)
    return query.order_by(TimelineEvent.created_at.desc()).limit(limit).all()


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    return incident


@router.get("/{incident_id}/timeline", response_model=list[TimelineEventOut])
def incident_timeline(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    window_start = incident.created_at - timedelta(minutes=10)
    return (
        db.query(TimelineEvent)
        .filter(TimelineEvent.camera_id == incident.camera_id)
        .filter(TimelineEvent.created_at >= window_start)
        .filter(TimelineEvent.created_at <= incident.created_at + timedelta(minutes=2))
        .order_by(TimelineEvent.created_at.asc())
        .limit(200)
        .all()
    )


@router.post("/{incident_id}/ask", response_model=AnswerOut)
async def ask_incident(incident_id: int, payload: IncidentQuestion, db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    answer = await answer_incident_question(incident, payload.question)
    return AnswerOut(answer=answer)


@router.get("/{incident_id}/report")
def incident_report(incident_id: int, db: Session = Depends(get_db)):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    camera = db.get(Camera, incident.camera_id) if incident.camera_id else None
    window_start = incident.created_at - timedelta(minutes=10)
    timeline = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.camera_id == incident.camera_id)
        .filter(TimelineEvent.created_at >= window_start)
        .order_by(TimelineEvent.created_at.asc()).limit(50).all()
    )
    incident_dict = {
        "id": incident.id,
        "camera_id": incident.camera_id,
        "camera_name": camera.name if camera else None,
        "summary": incident.summary,
        "threat_level": incident.threat_level,
        "threat_score": incident.threat_score,
        "threat_breakdown": incident.threat_breakdown,
        "reasoning": incident.reasoning,
        "prediction": incident.prediction,
        "recommendation": incident.recommendation,
        "scene_context": incident.scene_context,
        "detections": incident.detections,
        "sop_references": incident.sop_references,
        "snapshot_path": incident.snapshot_path,
    }
    timeline_dicts = [
        {"created_at": e.created_at, "event_type": e.event_type, "description": e.description}
        for e in timeline
    ]
    try:
        pdf = build_incident_pdf(incident_dict, timeline_dicts)
    except ImportError:
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "reportlab not installed")
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="awarex_incident_{incident.id}.pdf"'},
    )
