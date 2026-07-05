"""Live streaming: MJPEG feed and latest-snapshot per camera."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response, StreamingResponse

from app.video.pipeline import pipeline_manager

router = APIRouter(prefix="/streams", tags=["streams"])

_BOUNDARY = "awarexframe"


async def _mjpeg_generator(camera_id: int):
    pipeline = pipeline_manager.get(camera_id)
    last: bytes | None = None
    while pipeline is not None and pipeline.running:
        frame = pipeline.latest_jpeg
        if frame is not None and frame is not last:
            last = frame
            yield (
                f"--{_BOUNDARY}\r\nContent-Type: image/jpeg\r\n"
                f"Content-Length: {len(frame)}\r\n\r\n"
            ).encode() + frame + b"\r\n"
        await asyncio.sleep(0.05)
        pipeline = pipeline_manager.get(camera_id)


@router.get("/{camera_id}/mjpeg")
async def mjpeg_stream(camera_id: int):
    if not pipeline_manager.is_running(camera_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera pipeline is not running")
    return StreamingResponse(
        _mjpeg_generator(camera_id),
        media_type=f"multipart/x-mixed-replace; boundary={_BOUNDARY}",
    )


@router.get("/{camera_id}/snapshot")
async def snapshot(camera_id: int):
    pipeline = pipeline_manager.get(camera_id)
    if pipeline is None or pipeline.latest_jpeg is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No frame available")
    return Response(content=pipeline.latest_jpeg, media_type="image/jpeg")


@router.get("/{camera_id}/status")
async def stream_status(camera_id: int):
    pipeline = pipeline_manager.get(camera_id)
    if pipeline is None:
        return {"camera_id": camera_id, "running": False}
    return {
        "camera_id": camera_id,
        "running": pipeline.running,
        "threat": pipeline.latest_threat,
        "memory": pipeline.memory.summarize(),
    }
