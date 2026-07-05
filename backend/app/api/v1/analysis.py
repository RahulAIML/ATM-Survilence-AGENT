"""Single-frame analysis endpoints (preserves the original prototype workflow:
browser captures a frame → backend detects and reasons)."""

from __future__ import annotations

import asyncio
import base64

import cv2
import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import settings
from app.cv.annotate import annotate_frame, encode_jpeg
from app.cv.privacy import blur_faces
from app.cv.registry import registry
from app.services.incidents import create_incident_from_pipeline

router = APIRouter(prefix="/analysis", tags=["analysis"])

MAX_IMAGE_BYTES = 15 * 1024 * 1024


def _decode_image(contents: bytes) -> np.ndarray:
    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Image exceeds 15MB")
    frame = cv2.imdecode(np.frombuffer(contents, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is not a decodable image")
    return frame


def _detect_sync(frame: np.ndarray) -> list[dict]:
    detections: list[dict] = []
    for detector in registry.all():
        try:
            detections.extend(detector.detect(frame))
        except Exception:  # noqa: BLE001
            continue
    return detections


@router.post("/detect")
async def detect(file: UploadFile = File(...)):
    """Run all detectors on one frame; returns detections + annotated image."""
    contents = await file.read()
    frame = _decode_image(contents)
    detections = await asyncio.to_thread(_detect_sync, frame)
    display = blur_faces(frame) if settings.PRIVACY_FACE_BLUR else frame
    annotated = annotate_frame(display, detections)
    return {
        "detections": detections,
        "annotated_image": base64.b64encode(encode_jpeg(annotated)).decode(),
    }


@router.post("/reason")
async def reason(file: UploadFile = File(...)):
    """Full single-frame pipeline: detect → 11-agent analysis → persist incident."""
    contents = await file.read()
    frame = _decode_image(contents)
    detections = await asyncio.to_thread(_detect_sync, frame)
    display = blur_faces(frame) if settings.PRIVACY_FACE_BLUR else frame
    jpeg = encode_jpeg(display, quality=85)
    result = await create_incident_from_pipeline(
        camera_id=None,
        camera_name="Manual analysis",
        frame_jpeg=jpeg,
        detections=detections,
        memory=None,
    )
    annotated = annotate_frame(display, detections,
                               threat_level=result["threat_level"],
                               threat_score=result["threat_score"])
    return {
        "id": result["id"],
        "summary": result["summary"],
        "threat_level": result["threat_level"],
        "threat_score": result["threat_score"],
        "reasoning": result["reasoning"],
        "prediction": result["prediction"],
        "recommendation": result["recommendation"],
        "agent_outputs": result["agent_outputs"],
        "annotated_image": base64.b64encode(encode_jpeg(annotated)).decode(),
    }
