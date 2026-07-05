"""Unit tests for temporal memory and behavior analytics."""

from app.memory.temporal import TemporalMemory

FRAME = (640, 480)


def det(cls: str, track_id: int, x: float, y: float, size: float = 40) -> dict:
    return {"class": cls, "confidence": 0.9, "track_id": track_id,
            "bbox": [x, y, x + size, y + size], "source": "test"}


def feed(memory: TemporalMemory, detections: list[dict], t: float) -> list[dict]:
    return memory.update(detections, FRAME, now=t)


def test_object_entry_and_exit_events():
    memory = TemporalMemory(1)
    events = feed(memory, [det("person", 1, 100, 100)], t=0)
    assert any(e["event_type"] == "object_entered" for e in events)
    events = feed(memory, [], t=15)  # track expires after 10s unseen
    assert any(e["event_type"] == "object_left" for e in events)


def test_loitering_detection():
    memory = TemporalMemory(1, loiter_seconds=30)
    for t in range(0, 61, 5):
        events = feed(memory, [det("person", 1, 100 + (t % 3), 100)], t=float(t))
    assert any(e["event_type"] == "loitering" for e in memory.events)


def test_running_detection():
    memory = TemporalMemory(1, running_speed_px_s=200)
    events_all = []
    for i in range(6):
        events_all += feed(memory, [det("person", 1, 50 + i * 60, 100)], t=i * 0.2)
    assert any(e["event_type"] == "running" for e in events_all)


def test_abandoned_object_detection():
    memory = TemporalMemory(1, abandoned_seconds=20)
    # Person drops a backpack, then walks away
    for t in range(0, 10, 2):
        feed(memory, [det("person", 1, 300, 200), det("backpack", 2, 310, 230)], t=float(t))
    # Person leaves; bag remains stationary
    for t in range(10, 45, 2):
        feed(memory, [det("backpack", 2, 310, 230)], t=float(t))
    assert any(e["event_type"] == "abandoned_object" for e in memory.events)


def test_zone_intrusion():
    zones = [{"name": "vault", "polygon": [[0.5, 0.5], [1.0, 0.5], [1.0, 1.0], [0.5, 1.0]]}]
    memory = TemporalMemory(1, zones=zones)
    feed(memory, [det("person", 1, 100, 100)], t=0)          # outside
    events = feed(memory, [det("person", 1, 500, 400)], t=1)  # inside zone
    assert any(e["event_type"] == "zone_intrusion" for e in events)


def test_crowd_detection():
    memory = TemporalMemory(1, crowd_threshold=4)
    dets = [det("person", i, 50 + i * 60, 200) for i in range(1, 6)]
    feed(memory, dets, t=0)
    events = feed(memory, dets, t=1)
    all_events = list(memory.events)
    assert any(e["event_type"] == "crowd_gathering" for e in all_events)


def test_weapon_event_from_detection():
    memory = TemporalMemory(1)
    events = feed(memory, [det("knife", 3, 200, 200)], t=0)
    assert any(e["event_type"] == "weapon_detected" for e in events)


def test_memory_summary_mentions_tracks():
    memory = TemporalMemory(1)
    for t in range(0, 20, 5):
        feed(memory, [det("person", 7, 100, 100)], t=float(t))
    summary = memory.summarize(now=20.0)
    assert "person #7" in summary
    assert "Events in the last 5 minutes" in summary
