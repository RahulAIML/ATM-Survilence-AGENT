"""Backend-owned video ingestion and analysis pipeline.

One CameraPipeline per camera source (webcam index / video file / RTSP / HTTP).
The loop:
  read frame → (every Nth frame) detectors in a worker thread → temporal memory
  → behavior events → threat engine → annotate → publish latest JPEG (MJPEG)
  → if Threat Index crosses the incident threshold (with cooldown) → run the
    11-agent workflow asynchronously → persist incident + side effects.

CV inference runs in threads so the event loop never blocks.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any

import cv2
import numpy as np

from app.core.config import settings
from app.cv.annotate import annotate_frame, encode_jpeg
from app.cv.privacy import blur_faces
from app.cv.registry import registry
from app.events.bus import event_bus
from app.memory.temporal import TemporalMemory
from app.threat.engine import threat_engine

logger = logging.getLogger(__name__)


def _open_capture(source_type: str, source: str) -> cv2.VideoCapture:
    if source_type == "webcam":
        return cv2.VideoCapture(int(source), cv2.CAP_DSHOW)
    return cv2.VideoCapture(source)  # file path, rtsp:// or http:// URL


class CameraPipeline:
    def __init__(self, camera_id: int, name: str, source_type: str, source: str,
                 zones: list[dict] | None = None) -> None:
        self.camera_id = camera_id
        self.name = name
        self.source_type = source_type
        self.source = source
        self.memory = TemporalMemory(
            camera_id,
            loiter_seconds=settings.LOITER_SECONDS,
            abandoned_seconds=settings.ABANDONED_SECONDS,
            running_speed_px_s=settings.RUNNING_SPEED_PX_S,
            crowd_threshold=settings.CROWD_DENSITY_THRESHOLD,
            zones=zones,
        )
        self._task: asyncio.Task | None = None
        self._running = False
        self._latest_jpeg: bytes | None = None
        self._latest_raw: np.ndarray | None = None
        self._latest_detections: list[dict] = []
        self._latest_threat: dict[str, Any] = {"score": 0.0, "level": "LOW", "contributions": []}
        self._last_incident_ts = 0.0
        self._frame_count = 0
        self._analyzing_incident = False

    # ------------------------------------------------------------ lifecycle

    @property
    def running(self) -> bool:
        return self._running

    @property
    def latest_jpeg(self) -> bytes | None:
        return self._latest_jpeg

    @property
    def latest_threat(self) -> dict[str, Any]:
        return self._latest_threat

    def start(self) -> None:
        """Must be called from a running event loop (async endpoint or lifespan)."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):  # noqa: BLE001
                pass
            self._task = None

    # ------------------------------------------------------------ main loop

    async def _run(self) -> None:
        logger.info("Camera %s (%s) pipeline starting", self.camera_id, self.name)
        cap = await asyncio.to_thread(_open_capture, self.source_type, self.source)
        if not cap.isOpened():
            logger.error("Camera %s: cannot open source %s", self.camera_id, self.source)
            self._running = False
            await event_bus.broadcast({"type": "camera_status", "data": {
                "camera_id": self.camera_id, "status": "error", "detail": "cannot open source"}})
            return

        is_file = self.source_type == "file"
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        frame_delay = 1.0 / min(max(fps, 5.0), 30.0)

        try:
            while self._running:
                ok, frame = await asyncio.to_thread(cap.read)
                if not ok or frame is None:
                    if is_file:
                        logger.info("Camera %s: video file finished", self.camera_id)
                        break
                    await asyncio.sleep(1.0)  # transient stream hiccup; retry
                    cap.release()
                    cap = await asyncio.to_thread(_open_capture, self.source_type, self.source)
                    continue

                self._frame_count += 1
                if self._frame_count % settings.FRAME_ANALYSIS_INTERVAL == 0:
                    await self._analyze_frame(frame)
                else:
                    # Re-annotate the passthrough frame with the latest known state
                    self._publish_frame(frame)

                await asyncio.sleep(frame_delay if is_file else 0.01)
        except asyncio.CancelledError:
            pass
        finally:
            cap.release()
            self._running = False
            logger.info("Camera %s pipeline stopped", self.camera_id)

    async def _analyze_frame(self, frame: np.ndarray) -> None:
        detections = await asyncio.to_thread(self._run_detectors, frame)
        h, w = frame.shape[:2]
        new_events = self.memory.update(detections, (w, h))
        self._latest_detections = detections
        self._latest_threat = threat_engine.evaluate(self.memory.recent_events(300))

        self._publish_frame(frame)

        if new_events:
            await self._persist_events(new_events)
            await event_bus.broadcast({"type": "timeline", "data": {
                "camera_id": self.camera_id,
                "events": [
                    {"event_type": e["event_type"], "description": e["description"],
                     "timestamp": e["timestamp"]} for e in new_events
                ],
                "threat": {"score": self._latest_threat["score"], "level": self._latest_threat["level"]},
            }})

        await self._maybe_trigger_incident(frame)

    def _run_detectors(self, frame: np.ndarray) -> list[dict]:
        detections: list[dict] = []
        for detector in registry.all():
            try:
                detections.extend(detector.detect(frame))
            except Exception as exc:  # noqa: BLE001 — one detector must not kill the loop
                logger.warning("Detector %s failed: %s", detector.name, exc)
        return detections

    def _publish_frame(self, frame: np.ndarray) -> None:
        display = blur_faces(frame) if settings.PRIVACY_FACE_BLUR else frame
        annotated = annotate_frame(
            display,
            self._latest_detections,
            zones=self.memory.zones,
            threat_level=self._latest_threat["level"],
            threat_score=self._latest_threat["score"],
        )
        self._latest_jpeg = encode_jpeg(annotated)
        self._latest_raw = frame

    # -------------------------------------------------------- incident flow

    async def _maybe_trigger_incident(self, frame: np.ndarray) -> None:
        now = time.time()
        if (
            self._latest_threat["score"] < settings.INCIDENT_THREAT_THRESHOLD
            or now - self._last_incident_ts < settings.INCIDENT_COOLDOWN_SECONDS
            or self._analyzing_incident
        ):
            return
        self._last_incident_ts = now
        self._analyzing_incident = True
        snapshot = frame.copy()
        asyncio.create_task(self._run_incident(snapshot))

    async def _run_incident(self, frame: np.ndarray) -> None:
        try:
            from app.services.incidents import create_incident_from_pipeline

            display = blur_faces(frame) if settings.PRIVACY_FACE_BLUR else frame
            jpeg = encode_jpeg(display, quality=85)
            await create_incident_from_pipeline(
                camera_id=self.camera_id,
                camera_name=self.name,
                frame_jpeg=jpeg,
                detections=self._latest_detections,
                memory=self.memory,
            )
        except Exception:  # noqa: BLE001
            logger.exception("Incident analysis failed for camera %s", self.camera_id)
        finally:
            self._analyzing_incident = False

    async def _persist_events(self, events: list[dict]) -> None:
        def _write() -> None:
            from app.db.base import SessionLocal
            from app.db.models import TimelineEvent

            with SessionLocal() as db:
                for e in events:
                    db.add(TimelineEvent(
                        camera_id=self.camera_id,
                        event_type=e["event_type"],
                        description=e["description"],
                        track_id=e.get("track_id"),
                        meta=e.get("meta"),
                    ))
                db.commit()

        await asyncio.to_thread(_write)


class PipelineManager:
    """Registry of running camera pipelines."""

    def __init__(self) -> None:
        self._pipelines: dict[int, CameraPipeline] = {}

    def get(self, camera_id: int) -> CameraPipeline | None:
        return self._pipelines.get(camera_id)

    def is_running(self, camera_id: int) -> bool:
        p = self._pipelines.get(camera_id)
        return p.running if p else False

    def start(self, camera_id: int, name: str, source_type: str, source: str,
              zones: list[dict] | None = None) -> CameraPipeline:
        existing = self._pipelines.get(camera_id)
        if existing and existing.running:
            return existing
        pipeline = CameraPipeline(camera_id, name, source_type, source, zones)
        self._pipelines[camera_id] = pipeline
        pipeline.start()
        return pipeline

    async def stop(self, camera_id: int) -> bool:
        pipeline = self._pipelines.pop(camera_id, None)
        if pipeline:
            await pipeline.stop()
            return True
        return False

    async def stop_all(self) -> None:
        for camera_id in list(self._pipelines):
            await self.stop(camera_id)

    @property
    def running_ids(self) -> list[int]:
        return [cid for cid, p in self._pipelines.items() if p.running]


pipeline_manager = PipelineManager()


def save_snapshot(jpeg: bytes) -> str:
    """Persist a snapshot JPEG; returns a path relative to the media dir."""
    name = f"{int(time.time())}_{uuid.uuid4().hex[:8]}.jpg"
    path = settings.snapshots_dir / name
    path.write_bytes(jpeg)
    return f"snapshots/{name}"
