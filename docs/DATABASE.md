# AwareX — Database Design

SQLite in development; PostgreSQL-ready (all types are portable, JSON columns map to JSONB).

## ER diagram

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string hashed_password
        string role "admin|operator|viewer"
        bool is_active
        datetime created_at
    }
    CAMERAS {
        int id PK
        string name
        string source_type "webcam|file|rtsp|http"
        string source
        string location
        bool enabled
        json zones "restricted-zone polygons"
        datetime created_at
    }
    INCIDENTS {
        int id PK
        int camera_id FK
        text summary
        string threat_level
        float threat_score
        json threat_breakdown "explainable contributions"
        text reasoning
        text prediction
        text recommendation
        text scene_context
        json detections
        json agent_outputs "11-agent trace"
        json sop_references
        string snapshot_path
        datetime created_at
    }
    TIMELINE_EVENTS {
        int id PK
        int camera_id FK
        int incident_id FK "nullable"
        string event_type
        text description
        int track_id
        json meta
        datetime created_at
    }
    OBJECT_TRACKS {
        int id PK
        int camera_id FK
        int track_id
        string class_name
        datetime first_seen
        datetime last_seen
        float dwell_seconds
        json meta
    }
    NOTIFICATIONS {
        int id PK
        int incident_id FK
        string channel "email|whatsapp|browser"
        string status "sent|failed|mocked"
        text detail
        datetime created_at
    }
    AUDIT_LOGS {
        int id PK
        string actor
        string action
        text detail
        datetime created_at
    }

    CAMERAS ||--o{ INCIDENTS : records
    CAMERAS ||--o{ TIMELINE_EVENTS : produces
    CAMERAS ||--o{ OBJECT_TRACKS : tracks
    INCIDENTS ||--o{ TIMELINE_EVENTS : contextualizes
    INCIDENTS ||--o{ NOTIFICATIONS : triggers
```

## Design notes

- **Media on disk, paths in DB** — snapshots are files under `backend/media/snapshots/`; the DB stores relative paths (unlike the prototype, which stored base64 in a column).
- **JSON columns** hold naturally document-shaped data (agent traces, threat breakdowns, detections) — queryable in PostgreSQL via JSONB operators.
- **Explainability is persisted** — `threat_breakdown` stores every weighted, decayed contribution so any past classification can be audited.
- Indices on `threat_level`, `created_at`, `camera_id`, `event_type` cover the dashboard/history/search query patterns.

## PostgreSQL migration

1. Provision a database, e.g. `awarex`.
2. Set `DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/awarex` and `pip install psycopg2-binary`.
3. Tables are created automatically at startup (`Base.metadata.create_all`). For production schema evolution, add Alembic (`alembic init`, autogenerate against `app.db.base.Base.metadata`).
