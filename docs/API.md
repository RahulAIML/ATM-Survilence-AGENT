# AwareX — API Reference

Base URL: `http://localhost:8000` · Interactive docs: `/docs` (Swagger) and `/redoc`.
All v1 routes are under `/api/v1`. When `AUTH_ENABLED=true`, send `Authorization: Bearer <token>`.

## Auth
| Method | Path | Body | Notes |
|---|---|---|---|
| POST | `/auth/login` | `{email, password}` | → `{access_token, user}` |
| POST | `/auth/register` | `{email, password, role}` | admin-only when auth enforced |
| GET | `/auth/me` | — | current user or null |

## Cameras
| Method | Path | Notes |
|---|---|---|
| GET | `/cameras` | list (includes `running` state) |
| POST | `/cameras` | `{name, source_type: webcam\|file\|rtsp\|http, source, location?, zones?}` |
| PATCH | `/cameras/{id}` | partial update |
| DELETE | `/cameras/{id}` | stops pipeline first |
| POST | `/cameras/{id}/start` | start analysis pipeline |
| POST | `/cameras/{id}/stop` | stop pipeline |
| POST | `/cameras/upload` | multipart video file → registers a `file` camera |

`zones` format: `[{"name": "vault", "polygon": [[0.5,0.5],[1,0.5],[1,1],[0.5,1]]}]` (relative 0–1 coords).

## Streams
| Method | Path | Notes |
|---|---|---|
| GET | `/streams/{camera_id}/mjpeg` | live annotated MJPEG (use in `<img src>`) |
| GET | `/streams/{camera_id}/snapshot` | latest annotated JPEG |
| GET | `/streams/{camera_id}/status` | `{running, threat, memory}` |

## Incidents
| Method | Path | Notes |
|---|---|---|
| GET | `/incidents?threat_level=&camera_id=&limit=&offset=` | list |
| GET | `/incidents/{id}` | full detail incl. agent trace, threat breakdown |
| GET | `/incidents/{id}/timeline` | behaviour events ±10 min window |
| POST | `/incidents/{id}/ask` | `{question}` → LLM Q&A over the record |
| GET | `/incidents/{id}/report` | downloadable PDF |
| GET | `/incidents/analytics` | dashboard statistics |
| GET | `/incidents/timeline?camera_id=&limit=` | global event feed |

## Search
| Method | Path | Notes |
|---|---|---|
| POST | `/search` | `{query: "show weapon detections this week"}` → `{interpretation, results, answer?}` |

## Analysis (single frame)
| Method | Path | Notes |
|---|---|---|
| POST | `/analysis/detect` | multipart image → detections + annotated image |
| POST | `/analysis/reason` | multipart image → full 11-agent analysis, persists incident |

## System
| Method | Path | Notes |
|---|---|---|
| GET | `/system/health` | capabilities: detectors, LLM, KB backend, running cameras |
| GET | `/system/threat-config` | current weights/thresholds |
| PUT | `/system/threat-config` | update weights/decay/thresholds (persists to JSON) |
| GET | `/system/audit` | audit log (operator) |

## WebSocket `/ws/events`
Server pushes JSON messages:

```jsonc
{"type": "incident",      "data": {id, summary, threat_level, threat_score, prediction, recommendation, snapshot_path, timestamp}}
{"type": "timeline",      "data": {camera_id, events: [{event_type, description, timestamp}], threat: {score, level}}}
{"type": "alert",         "data": {incident_id, threat_level, summary}}          // HIGH/CRITICAL only
{"type": "camera_status", "data": {camera_id, status, detail}}
```

## Legacy (prototype-compatible)
`POST /detect`, `POST /reason`, `GET /history` — kept working from the original prototype.
