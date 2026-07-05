"""Pydantic request/response schemas for the AwareX API."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

ThreatLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


# --- Auth ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    role: Literal["admin", "operator", "viewer"] = "viewer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginIn(BaseModel):
    email: EmailStr
    password: str


# --- Cameras ---
class ZoneDef(BaseModel):
    name: str
    polygon: list[list[float]]  # relative coords [[x, y], ...] each in 0..1


class CameraCreate(BaseModel):
    name: str
    source_type: Literal["webcam", "file", "rtsp", "http"]
    source: str
    location: str = ""
    enabled: bool = True
    zones: list[ZoneDef] | None = None


class CameraUpdate(BaseModel):
    name: str | None = None
    source: str | None = None
    location: str | None = None
    enabled: bool | None = None
    zones: list[ZoneDef] | None = None


class CameraOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    source_type: str
    source: str
    location: str
    enabled: bool
    zones: Any | None = None
    created_at: datetime
    running: bool = False


# --- Detections / analysis ---
class Detection(BaseModel):
    class_name: str = Field(alias="class")
    confidence: float
    bbox: list[float]
    track_id: int | None = None

    model_config = ConfigDict(populate_by_name=True)


class FrameAnalysis(BaseModel):
    detections: list[dict[str, Any]]
    annotated_image: str | None = None
    threat_score: float = 0.0
    threat_level: ThreatLevel = "LOW"
    events: list[dict[str, Any]] = []


# --- Incidents ---
class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    camera_id: int | None
    summary: str
    threat_level: str
    threat_score: float
    threat_breakdown: Any | None = None
    reasoning: str
    prediction: str
    recommendation: str
    scene_context: str
    detections: Any | None = None
    agent_outputs: Any | None = None
    sop_references: Any | None = None
    snapshot_path: str | None
    created_at: datetime


class IncidentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    camera_id: int | None
    summary: str
    threat_level: str
    threat_score: float
    snapshot_path: str | None
    created_at: datetime


class TimelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    camera_id: int | None
    incident_id: int | None
    event_type: str
    description: str
    track_id: int | None
    meta: Any | None = None
    created_at: datetime


class IncidentQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class AnswerOut(BaseModel):
    answer: str


# --- Search ---
class SearchQuery(BaseModel):
    query: str = Field(min_length=2, max_length=500)


class SearchResult(BaseModel):
    interpretation: dict[str, Any]
    results: list[IncidentListItem]
    answer: str | None = None


# --- Threat config ---
class ThreatConfigOut(BaseModel):
    weights: dict[str, float]
    decay_half_life_seconds: float
    level_thresholds: dict[str, float]


# --- Analytics ---
class AnalyticsOut(BaseModel):
    total_incidents: int
    incidents_by_level: dict[str, int]
    incidents_last_24h: int
    events_by_type: dict[str, int]
    incidents_per_day: list[dict[str, Any]]
    top_event_types: list[dict[str, Any]]
    active_cameras: int
