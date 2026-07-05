# AwareX — Testing Guide

## Automated suite

```bash
cd backend
.venv\Scripts\python -m pytest tests -v
```

32 tests across four modules (all pass without a Gemini key or GPU — the suite exercises the rule-based fallbacks deliberately):

| File | Covers |
|---|---|
| `test_threat_engine.py` | scoring, decay, level thresholds, explainability, runtime config updates |
| `test_temporal_memory.py` | entry/exit, loitering, running, abandoned object, zone intrusion, crowd, weapon events, memory summaries |
| `test_agents.py` | full 11-agent workflow end-to-end: trace completeness, escalation, SOP retrieval, calm-scene path |
| `test_api.py` / `test_security.py` | health, auth (login/JWT/PBKDF2), camera CRUD, threat config, analytics, NL-search fallback, upload validation, legacy endpoints |

Tests run against an isolated temp SQLite DB (see `tests/conftest.py`).

## Manual test plan

| # | Scenario | Steps | Expected |
|---|---|---|---|
| 1 | Webcam quick analysis | Dashboard → Browser Webcam → ANALYZE SCENE | Threat card fills with summary/reasoning/prediction; incident appears in list |
| 2 | Managed camera | Cameras → add webcam `0` → START → Dashboard → Managed Cameras | Live annotated MJPEG with threat banner |
| 3 | Loitering | Stand still in frame ≥ 60 s | `loitering` timeline event; Threat Index rises |
| 4 | Abandoned object | Place a backpack, walk out of frame ≥ 30 s | `abandoned_object` event; incident at threshold; bomb-threat SOP referenced |
| 5 | Video upload | Cameras → Upload video → START | File plays through pipeline; incidents recorded; pipeline ends at EOF |
| 6 | Incident detail | Open incident → expand agent trace → ask "why HIGH?" | 11 agent entries; grounded answer |
| 7 | PDF report | Incident → Download PDF | PDF with snapshot, breakdown table, timeline, recommendations |
| 8 | NL search | Search → "summarize today's incidents" | Filtered results + AI answer (or keyword fallback note without key) |
| 9 | Alerts | Configure SMTP/Twilio; trigger HIGH incident | Email + WhatsApp received; browser notification |
| 10 | Auth | Set `AUTH_ENABLED=true`; restart | Mutating endpoints 401 without token; login works |
| 11 | Degradation | Remove `GEMINI_API_KEY`; restart | Everything still works; reasoning marked rule-based |
| 12 | RTSP/IP | Add phone IP Webcam URL (`http://…:8080/video`) → START | Live analysis of phone camera |
