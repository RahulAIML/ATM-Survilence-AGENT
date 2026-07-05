"""AwareX application entrypoint.

Assembles the API, registers detectors, seeds the admin user, loads the SOP
knowledge base, restarts enabled camera pipelines, and keeps the original
prototype endpoints (/detect, /reason, /history, /ws/events) working.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app import __version__
from app.api.v1 import analysis, auth, cameras, incidents, search, streams, system
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import hash_password
from app.db.base import get_db, init_db
from app.events.bus import event_bus

logger = logging.getLogger(__name__)


def _register_detectors() -> None:
    from app.cv.registry import registry
    from app.cv.specialized import CustomYoloDetector, FireHeuristicDetector
    from app.cv.yolo_detector import YoloTrackDetector
    from app.cv.pose_detector import PoseDetector

    registry.register(YoloTrackDetector())
    if settings.ENABLE_POSE_DETECTOR:
        registry.register(PoseDetector())
    registry.register(FireHeuristicDetector())
    if settings.FIRE_WEIGHTS:
        registry.register(CustomYoloDetector("fire_model", settings.FIRE_WEIGHTS))
    if settings.WEAPON_WEIGHTS:
        registry.register(CustomYoloDetector("weapon_model", settings.WEAPON_WEIGHTS))


def _seed_admin() -> None:
    from app.db.base import SessionLocal
    from app.db.models import User

    with SessionLocal() as db:
        if db.query(User).filter(User.email == settings.ADMIN_EMAIL).first() is None:
            db.add(User(email=settings.ADMIN_EMAIL,
                        hashed_password=hash_password(settings.ADMIN_PASSWORD),
                        role="admin"))
            db.commit()
            logger.info("Seeded admin user %s", settings.ADMIN_EMAIL)


async def _autostart_cameras() -> None:
    from app.db.base import SessionLocal
    from app.db.models import Camera
    from app.video.pipeline import pipeline_manager

    with SessionLocal() as db:
        enabled = db.query(Camera).filter(Camera.enabled.is_(True),
                                          Camera.source_type != "file").all()
        for camera in enabled:
            try:
                pipeline_manager.start(camera.id, camera.name, camera.source_type,
                                       camera.source, camera.zones)
            except Exception:  # noqa: BLE001
                logger.exception("Failed to autostart camera %s", camera.id)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.DEBUG)
    settings.ensure_dirs()
    init_db()
    _seed_admin()
    _register_detectors()
    from app.rag.knowledge_base import knowledge_base

    knowledge_base.load()
    await _autostart_cameras()
    logger.info("%s v%s started", settings.APP_NAME, __version__)
    yield
    from app.video.pipeline import pipeline_manager

    await pipeline_manager.stop_all()


app = FastAPI(
    title="AwareX — Surveillance Intelligence Platform",
    description="Memory-Augmented Multi-Agent Autonomous Surveillance Intelligence",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_V1 = "/api/v1"
for router in (auth.router, cameras.router, streams.router, incidents.router,
               search.router, system.router, analysis.router):
    app.include_router(router, prefix=API_V1)

app.mount("/media", StaticFiles(directory=settings.MEDIA_DIR), name="media")


# --------------------------------------------------------------- root + ws

@app.get("/")
def read_root():
    return {"status": "System Operational", "service": settings.APP_NAME, "version": __version__}


@app.websocket("/ws/events")
async def websocket_endpoint(websocket: WebSocket):
    await event_bus.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # keep-alive; client pings
    except (WebSocketDisconnect, Exception):  # noqa: BLE001
        await event_bus.disconnect(websocket)


# ------------------------------------------- legacy prototype compatibility

@app.post("/detect", include_in_schema=False)
async def legacy_detect(file: UploadFile = File(...)):
    return await analysis.detect(file)


@app.post("/reason", include_in_schema=False)
async def legacy_reason(file: UploadFile = File(...)):
    return await analysis.reason(file)


@app.get("/history", include_in_schema=False)
def legacy_history(db: Session = Depends(get_db)):
    from app.db.models import Incident

    return db.query(Incident).order_by(Incident.created_at.desc()).limit(50).all()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.BACKEND_PORT, reload=settings.DEBUG)
