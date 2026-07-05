"""Temporal memory: per-camera event/track memory that powers behavioral analytics.

This is what makes AwareX memory-augmented rather than per-frame: tracks keep
history (positions, dwell time, speed), and behavior rules (loitering, running,
abandoned objects, zone intrusion, crowd density, fight proximity) fire *events*
that feed the threat engine and the agent graph.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any

BAG_CLASSES = {"backpack", "suitcase", "handbag"}
PERSON_CLASSES = {"person"}


@dataclass
class TrackState:
    track_id: int
    class_name: str
    first_seen: float
    last_seen: float
    positions: deque = field(default_factory=lambda: deque(maxlen=60))  # (t, cx, cy)
    bbox: list[float] = field(default_factory=list)
    flags: set = field(default_factory=set)  # events already emitted for this track

    @property
    def dwell_seconds(self) -> float:
        return self.last_seen - self.first_seen

    def centroid(self) -> tuple[float, float] | None:
        return (self.positions[-1][1], self.positions[-1][2]) if self.positions else None

    def speed_px_s(self, window: float = 1.0) -> float:
        """Average speed over the last `window` seconds."""
        if len(self.positions) < 2:
            return 0.0
        now = self.positions[-1][0]
        pts = [p for p in self.positions if now - p[0] <= window]
        if len(pts) < 2:
            return 0.0
        dt = pts[-1][0] - pts[0][0]
        if dt <= 0:
            return 0.0
        dx = pts[-1][1] - pts[0][1]
        dy = pts[-1][2] - pts[0][2]
        return ((dx * dx + dy * dy) ** 0.5) / dt

    def displacement_px(self, seconds: float) -> float:
        """Net movement over the trailing `seconds` window (small = stationary)."""
        if len(self.positions) < 2:
            return 0.0
        now = self.positions[-1][0]
        pts = [p for p in self.positions if now - p[0] <= seconds]
        if len(pts) < 2:
            return 0.0
        dx = pts[-1][1] - pts[0][1]
        dy = pts[-1][2] - pts[0][2]
        return (dx * dx + dy * dy) ** 0.5


def _point_in_polygon(x: float, y: float, polygon: list[list[float]]) -> bool:
    """Ray-casting point-in-polygon test."""
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


class TemporalMemory:
    """Event + track memory for a single camera."""

    def __init__(
        self,
        camera_id: int,
        loiter_seconds: float = 60.0,
        abandoned_seconds: float = 30.0,
        running_speed_px_s: float = 250.0,
        crowd_threshold: int = 8,
        zones: list[dict] | None = None,
        max_events: int = 500,
    ) -> None:
        self.camera_id = camera_id
        self.loiter_seconds = loiter_seconds
        self.abandoned_seconds = abandoned_seconds
        self.running_speed_px_s = running_speed_px_s
        self.crowd_threshold = crowd_threshold
        self.zones = zones or []
        self.tracks: dict[int, TrackState] = {}
        self.events: deque[dict[str, Any]] = deque(maxlen=max_events)
        self._crowd_flagged = False
        self.frame_size: tuple[int, int] = (0, 0)  # (w, h)

    # ------------------------------------------------------------------ update

    def update(
        self, detections: list[dict], frame_size: tuple[int, int], now: float | None = None
    ) -> list[dict[str, Any]]:
        """Ingest one frame's detections; return newly detected behavior events."""
        now = now if now is not None else time.time()
        self.frame_size = frame_size
        new_events: list[dict[str, Any]] = []

        seen_ids: set[int] = set()
        for det in detections:
            tid = det.get("track_id")
            if tid is None:
                continue
            seen_ids.add(tid)
            cx = (det["bbox"][0] + det["bbox"][2]) / 2
            cy = (det["bbox"][1] + det["bbox"][3]) / 2
            track = self.tracks.get(tid)
            if track is None:
                track = TrackState(tid, det["class"], now, now)
                self.tracks[tid] = track
                new_events.append(self._event("object_entered", f"{det['class']} #{tid} entered the scene", tid, now))
            track.last_seen = now
            track.bbox = det["bbox"]
            track.positions.append((now, cx, cy))

        # Expire tracks unseen for 10s
        expired = [tid for tid, t in self.tracks.items() if now - t.last_seen > 10.0]
        for tid in expired:
            t = self.tracks.pop(tid)
            new_events.append(self._event(
                "object_left",
                f"{t.class_name} #{tid} left after {t.dwell_seconds:.0f}s",
                tid, now, {"dwell_seconds": round(t.dwell_seconds, 1)},
            ))

        new_events.extend(self._behavior_checks(detections, now))

        # High-priority detector classes become events directly (no track needed)
        for det in detections:
            cls = det["class"]
            if cls in {"fire", "smoke"} and not self._recent_event(cls + "_detected", 20, now):
                new_events.append(self._event(f"{cls}_detected", f"{cls.capitalize()} detected (conf {det['confidence']:.2f})", None, now, {"confidence": det["confidence"]}))
            elif cls in {"knife", "gun", "weapon", "scissors", "rifle", "pistol"} and not self._recent_event("weapon_detected", 20, now):
                new_events.append(self._event("weapon_detected", f"Possible weapon ({cls}) detected (conf {det['confidence']:.2f})", det.get("track_id"), now, {"class": cls, "confidence": det["confidence"]}))
            elif cls == "person_fallen" and not self._recent_event("fall_detected", 15, now):
                new_events.append(self._event("fall_detected", "Person appears to have fallen", det.get("track_id"), now))

        self.events.extend(new_events)
        return new_events

    # ------------------------------------------------------------- behaviors

    def _behavior_checks(self, detections: list[dict], now: float) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        w, h = self.frame_size
        persons = [t for t in self.tracks.values() if t.class_name in PERSON_CLASSES and now - t.last_seen < 2]

        # Loitering: person present a long time with small net displacement
        for t in persons:
            if "loitering" not in t.flags and t.dwell_seconds >= self.loiter_seconds:
                if t.displacement_px(self.loiter_seconds) < max(w, 1) * 0.15:
                    t.flags.add("loitering")
                    events.append(self._event("loitering", f"Person #{t.track_id} loitering for {t.dwell_seconds:.0f}s", t.track_id, now, {"dwell_seconds": round(t.dwell_seconds)}))

        # Running: sustained high speed
        for t in persons:
            speed = t.speed_px_s(1.0)
            if speed >= self.running_speed_px_s and "running" not in t.flags:
                t.flags.add("running")
                events.append(self._event("running", f"Person #{t.track_id} moving fast ({speed:.0f}px/s)", t.track_id, now, {"speed_px_s": round(speed)}))
            elif speed < self.running_speed_px_s * 0.4:
                t.flags.discard("running")

        # Abandoned object: bag stationary with no person nearby
        for t in self.tracks.values():
            if t.class_name not in BAG_CLASSES or "abandoned" in t.flags:
                continue
            if now - t.last_seen > 2 or t.dwell_seconds < self.abandoned_seconds:
                continue
            if t.displacement_px(self.abandoned_seconds) > max(w, 1) * 0.05:
                continue
            c = t.centroid()
            if c is None:
                continue
            near_person = any(
                p.centroid() is not None
                and abs(p.centroid()[0] - c[0]) < w * 0.2
                and abs(p.centroid()[1] - c[1]) < h * 0.3
                for p in persons
            )
            if not near_person:
                t.flags.add("abandoned")
                events.append(self._event("abandoned_object", f"Unattended {t.class_name} #{t.track_id} for {t.dwell_seconds:.0f}s with no person nearby", t.track_id, now, {"class": t.class_name}))

        # Restricted zone intrusion (zone polygons are relative 0-1 coords)
        if self.zones and w and h:
            for t in persons:
                c = t.centroid()
                if c is None:
                    continue
                rx, ry = c[0] / w, c[1] / h
                for zone in self.zones:
                    zname = zone.get("name", "restricted zone")
                    flag = f"zone:{zname}"
                    if _point_in_polygon(rx, ry, zone.get("polygon", [])):
                        if flag not in t.flags:
                            t.flags.add(flag)
                            events.append(self._event("zone_intrusion", f"Person #{t.track_id} entered restricted zone '{zname}'", t.track_id, now, {"zone": zname}))
                    else:
                        t.flags.discard(flag)

        # Crowd density
        person_count = len(persons)
        if person_count >= self.crowd_threshold and not self._crowd_flagged:
            self._crowd_flagged = True
            events.append(self._event("crowd_gathering", f"Crowd of {person_count} people detected", None, now, {"count": person_count}))
        elif person_count < max(2, self.crowd_threshold // 2):
            self._crowd_flagged = False

        # Fight/violence proxy: two+ people very close with rapid movement
        if not self._recent_event("possible_fight", 20, now):
            for i, a in enumerate(persons):
                ca = a.centroid()
                if ca is None or a.speed_px_s(0.8) < self.running_speed_px_s * 0.5:
                    continue
                for b in persons[i + 1:]:
                    cb = b.centroid()
                    if cb is None or b.speed_px_s(0.8) < self.running_speed_px_s * 0.5:
                        continue
                    dist = ((ca[0] - cb[0]) ** 2 + (ca[1] - cb[1]) ** 2) ** 0.5
                    if dist < max(w, 1) * 0.08:
                        events.append(self._event("possible_fight", f"Rapid close-proximity movement between persons #{a.track_id} and #{b.track_id}", a.track_id, now, {"tracks": [a.track_id, b.track_id]}))
                        break
                else:
                    continue
                break

        return events

    # ------------------------------------------------------------- utilities

    def _event(self, event_type: str, description: str, track_id: int | None, now: float, meta: dict | None = None) -> dict[str, Any]:
        return {
            "camera_id": self.camera_id,
            "event_type": event_type,
            "description": description,
            "track_id": track_id,
            "meta": meta or {},
            "timestamp": now,
        }

    def _recent_event(self, event_type: str, within_seconds: float, now: float) -> bool:
        return any(e["event_type"] == event_type and now - e["timestamp"] < within_seconds for e in reversed(self.events))

    def recent_events(self, seconds: float = 300.0, now: float | None = None) -> list[dict[str, Any]]:
        now = now if now is not None else time.time()
        return [e for e in self.events if now - e["timestamp"] <= seconds]

    def summarize(self, now: float | None = None) -> str:
        """Natural-language memory summary consumed by the agent graph / LLM."""
        now = now if now is not None else time.time()
        lines: list[str] = []
        active = [t for t in self.tracks.values() if now - t.last_seen < 3]
        persons = [t for t in active if t.class_name == "person"]
        lines.append(f"Currently tracking {len(active)} objects ({len(persons)} people).")
        for t in sorted(active, key=lambda t: -t.dwell_seconds)[:8]:
            flags = f" [{', '.join(sorted(f for f in t.flags if not f.startswith('zone:')))}]" if t.flags else ""
            lines.append(f"- {t.class_name} #{t.track_id}: present {t.dwell_seconds:.0f}s, speed {t.speed_px_s():.0f}px/s{flags}")
        recent = self.recent_events(300, now)
        if recent:
            lines.append("Events in the last 5 minutes:")
            for e in recent[-12:]:
                ago = now - e["timestamp"]
                lines.append(f"- [{ago:.0f}s ago] {e['description']}")
        else:
            lines.append("No notable events in the last 5 minutes.")
        return "\n".join(lines)
