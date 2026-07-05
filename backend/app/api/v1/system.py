"""System endpoints: health, capabilities, threat config get/update, audit log."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import __version__
from app.api.deps import require_operator
from app.core.config import settings
from app.cv.registry import registry
from app.db.base import get_db
from app.db.models import AuditLog
from app.llm import gemini
from app.rag.knowledge_base import knowledge_base
from app.threat.engine import threat_engine
from app.video.pipeline import pipeline_manager

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def health():
    return {
        "status": "operational",
        "service": settings.APP_NAME,
        "version": __version__,
        "capabilities": {
            "detectors": registry.names,
            "llm": gemini.is_available(),
            "llm_model": settings.GEMINI_MODEL if gemini.is_available() else None,
            "knowledge_base": knowledge_base.backend,
            "privacy_face_blur": settings.PRIVACY_FACE_BLUR,
            "auth_enforced": settings.AUTH_ENABLED,
        },
        "running_cameras": pipeline_manager.running_ids,
    }


@router.get("/threat-config")
def get_threat_config():
    return threat_engine.config


@router.put("/threat-config")
def update_threat_config(config: dict[str, Any], db: Session = Depends(get_db),
                         _=Depends(require_operator)):
    updated = threat_engine.update_config(config)
    db.add(AuditLog(action="threat_config_updated", detail=str(list(config.keys()))))
    db.commit()
    return updated


@router.get("/audit")
def audit_log(db: Session = Depends(get_db), _=Depends(require_operator)):
    return [
        {"id": a.id, "actor": a.actor, "action": a.action, "detail": a.detail,
         "created_at": a.created_at}
        for a in db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
    ]
