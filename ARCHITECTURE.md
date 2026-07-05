# AwareX — Architecture

## 1. System overview

```mermaid
graph TD
    subgraph Sources
        W[Webcam] --> P
        V[Video File Upload] --> P
        R[RTSP / IP Camera] --> P
        B[Browser Webcam<br/>manual analysis] -->|JPEG frame| API
    end

    subgraph "Backend (FastAPI)"
        P[Camera Pipelines<br/>async, per-camera] --> D[Detector Registry<br/>YOLOv8+ByteTrack · Pose · Fire]
        D --> M[Temporal Memory<br/>tracks · dwell · timelines]
        M --> T[Threat Engine<br/>weighted + time-decayed, explainable]
        T -->|"Threat Index ≥ threshold"| AG[11-Agent LangGraph Workflow]
        AG --> KB[(ChromaDB<br/>SOP Knowledge Base)]
        AG --> G[Gemini API<br/>reasoning · prediction]
        AG --> DB[(SQLite / PostgreSQL)]
        AG --> N[Notifications<br/>SMTP · Twilio WhatsApp · Browser]
        AG --> PDF[PDF Report Generator]
        P -->|annotated JPEG| S[MJPEG Streamer]
        API[REST API /api/v1] --> DB
        WS[WebSocket /ws/events]
    end

    subgraph "Frontend (Next.js 14)"
        UI[Dashboard · Cameras · History<br/>Incident Detail · Search · Analytics]
    end

    S --> UI
    WS --> UI
    API --> UI
```

**Key design decisions**

1. **Backend-owned ingestion** — pipelines read sources directly (OpenCV), enabling RTSP/IP/24-7 operation; the browser-webcam path is kept for manual single-frame analysis.
2. **Selective attention** — detectors run every Nth frame continuously and cheaply; the LLM-backed agent workflow runs *only* when the explainable Threat Index crosses `INCIDENT_THREAT_THRESHOLD` (with a cooldown), keeping token cost near zero for calm scenes.
3. **Graceful degradation** — no Gemini key → rule-based reasoning; no ChromaDB → keyword SOP retrieval; no ultralytics → detectors self-deregister. The platform always boots.
4. **Privacy by design** — Haar-cascade face blurring is applied *before* frames are persisted or sent to the cloud LLM.

## 2. Multi-agent workflow (LangGraph)

```mermaid
graph LR
    A[1 Vision Analyst] --> B[2 Temporal Memory]
    B --> C[3 Context Understanding]
    C --> D[4 Threat Assessment]
    D --> E[5 Knowledge Retrieval<br/>ChromaDB RAG]
    E --> F[6 Reasoning<br/>Gemini + image]
    F --> G[7 Prediction]
    G --> H[8 Response Planning]
    H --> I[9 Report Generation]
    I --> J[10 Notification]
    J --> K[11 Dashboard]
```

Agents 1–5 and 8–11 are deterministic (fast, free, testable). Agent 6 makes **one** structured Gemini call whose JSON also carries the prediction (agent 7) — a deliberate cost/latency optimization documented in [docs/RESEARCH.md](docs/RESEARCH.md).

## 3. Incident sequence

```mermaid
sequenceDiagram
    participant Cam as Camera Pipeline
    participant Mem as Temporal Memory
    participant TE as Threat Engine
    participant AG as Agent Graph
    participant DB as Database
    participant FE as Dashboard

    loop every Nth frame
        Cam->>Cam: YOLOv8 + ByteTrack (worker thread)
        Cam->>Mem: update(detections)
        Mem-->>Cam: behaviour events (loitering, abandoned…)
        Cam->>TE: evaluate(recent events)
        Cam->>FE: annotated MJPEG + timeline (WS)
    end
    Note over Cam,TE: Threat Index ≥ threshold (cooldown ok)
    Cam->>AG: state{detections, memory summary, events, frame}
    AG->>AG: 11 agents (RAG → Gemini reasoning → plan)
    AG->>DB: incident + agent trace + snapshot
    AG->>FE: incident event (WS) + browser alert
    AG->>AG: email / WhatsApp if HIGH·CRITICAL
```

## 4. Data flow & storage

- **Snapshots** → `backend/media/snapshots/` (path stored in DB, served at `/media/...`)
- **Uploads** → `backend/media/uploads/`
- **Database** → 8 tables (see [docs/DATABASE.md](docs/DATABASE.md)): users, cameras, incidents, timeline_events, object_tracks, notifications, audit_logs
- **Vector store** → `backend/data/chroma/` (SOP embeddings)
- **Threat config** → `backend/config/threat_weights.json`, editable at runtime via `PUT /api/v1/system/threat-config`
