"""Camera management: CRUD, start/stop pipelines, video upload."""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_operator
from app.core.config import settings
from app.db.base import get_db
from app.db.models import AuditLog, Camera
from app.schemas import CameraCreate, CameraOut, CameraUpdate
from app.video.pipeline import pipeline_manager

router = APIRouter(prefix="/cameras", tags=["cameras"])

ALLOWED_VIDEO_SUFFIXES = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
MAX_UPLOAD_BYTES = 500 * 1024 * 1024


def _to_out(camera: Camera) -> CameraOut:
    out = CameraOut.model_validate(camera)
    out.running = pipeline_manager.is_running(camera.id)
    return out


@router.get("", response_model=list[CameraOut])
def list_cameras(db: Session = Depends(get_db)):
    return [_to_out(c) for c in db.query(Camera).order_by(Camera.id).all()]


@router.post("", response_model=CameraOut, status_code=201)
def create_camera(payload: CameraCreate, db: Session = Depends(get_db), _=Depends(require_operator)):
    camera = Camera(
        name=payload.name, source_type=payload.source_type, source=payload.source,
        location=payload.location, enabled=payload.enabled,
        zones=[z.model_dump() for z in payload.zones] if payload.zones else None,
    )
    db.add(camera)
    db.add(AuditLog(action="camera_created", detail=payload.name))
    db.commit()
    db.refresh(camera)
    return _to_out(camera)


@router.patch("/{camera_id}", response_model=CameraOut)
def update_camera(camera_id: int, payload: CameraUpdate, db: Session = Depends(get_db),
                  _=Depends(require_operator)):
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    data = payload.model_dump(exclude_unset=True)
    if "zones" in data and data["zones"] is not None:
        data["zones"] = [z if isinstance(z, dict) else z.model_dump() for z in data["zones"]]
    for key, value in data.items():
        setattr(camera, key, value)
    db.commit()
    db.refresh(camera)
    return _to_out(camera)


@router.delete("/{camera_id}", status_code=204)
async def delete_camera(camera_id: int, db: Session = Depends(get_db), _=Depends(require_operator)):
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    await pipeline_manager.stop(camera_id)
    db.delete(camera)
    db.add(AuditLog(action="camera_deleted", detail=str(camera_id)))
    db.commit()


@router.post("/{camera_id}/start", response_model=CameraOut)
async def start_camera(camera_id: int, db: Session = Depends(get_db), _=Depends(require_operator)):
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    pipeline_manager.start(camera.id, camera.name, camera.source_type, camera.source, camera.zones)
    return _to_out(camera)


@router.post("/{camera_id}/stop", response_model=CameraOut)
async def stop_camera(camera_id: int, db: Session = Depends(get_db), _=Depends(require_operator)):
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    await pipeline_manager.stop(camera_id)
    return _to_out(camera)


@router.post("/upload", response_model=CameraOut, status_code=201)
async def upload_video(file: UploadFile = File(...), db: Session = Depends(get_db),
                       _=Depends(require_operator)):
    """Upload a video file and register it as a 'file' camera, ready to analyze."""
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in ALLOWED_VIDEO_SUFFIXES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unsupported video type {suffix}")
    contents = await file.read()
    if len(contents) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File exceeds 500MB limit")
    dest = settings.uploads_dir / f"{int(time.time())}_{Path(file.filename or 'video').stem}{suffix}"
    dest.write_bytes(contents)
    camera = Camera(
        name=f"Upload: {file.filename}", source_type="file", source=str(dest),
        location="uploaded video", enabled=True,
    )
    db.add(camera)
    db.commit()
    db.refresh(camera)
    return _to_out(camera)
