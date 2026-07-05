# AwareX — Developer Guide

## Codebase tour

| Package | Responsibility | Key entry points |
|---|---|---|
| `app/core` | config (pydantic-settings), structured logging, JWT/PBKDF2 | `config.settings` |
| `app/db` | SQLAlchemy 2.0 models & session | `models.py`, `base.get_db` |
| `app/cv` | detector registry + implementations | `registry.registry`, `yolo_detector`, `pose_detector`, `specialized`, `privacy`, `annotate` |
| `app/memory` | temporal memory & behaviour analytics | `TemporalMemory.update() / summarize()` |
| `app/threat` | explainable threat engine | `threat_engine.evaluate()` |
| `app/rag` | SOP knowledge base (ChromaDB + keyword fallback) | `knowledge_base.retrieve()` |
| `app/llm` | Gemini client (google-genai), JSON mode, retries, fallback | `gemini.generate_json()` |
| `app/agents` | 11-agent LangGraph workflow | `graph.run_incident_analysis()` |
| `app/video` | camera pipelines + MJPEG | `pipeline_manager` |
| `app/services` | incident orchestration, NL search | `incidents.create_incident_from_pipeline()` |
| `app/api/v1` | REST routers | one module per resource |

## Conventions

- Type hints everywhere; Pydantic v2 schemas in `app/schemas.py` for all API I/O.
- CV inference is synchronous → always call via `asyncio.to_thread` from async code.
- DB writes from background tasks use short-lived `SessionLocal()` sessions inside `to_thread`.
- Never crash the pipeline: detector/LLM/notification failures are logged and degraded, not raised.
- Secrets only via `.env` (never committed — see `.gitignore`).

## Extension points

### Add a new detector
```python
# app/cv/my_detector.py
from app.cv.registry import Detector

class MyDetector(Detector):
    name = "my_detector"
    def detect(self, frame):
        return [{"class": "thing", "confidence": 0.9,
                 "bbox": [x1, y1, x2, y2], "track_id": None, "source": self.name}]
```
Register it in `app/main.py::_register_detectors()`. Emitted classes automatically appear in annotations; map special classes to events in `TemporalMemory.update()` and give them a weight in the threat config.

### Add a behaviour rule
Extend `TemporalMemory._behavior_checks()` — you have per-track position history, dwell times and speeds. Emit an event dict; add its weight to `DEFAULT_CONFIG` in `app/threat/engine.py`.

### Add an agent
Add a node function in `app/agents/graph.py`, append it to `_ORDERED_NODES` (order = execution order). Read/write the shared `AgentState`; call `_trace()` so it appears in the UI agent trace.

### Add an SOP
Drop a markdown file in `app/rag/sops/` — it is embedded into ChromaDB at next startup.

### Add an API endpoint
Create/extend a router in `app/api/v1/`, include it in `app/main.py`. Use `Depends(require_operator)` for mutating routes.

## Frontend

- `lib/api.ts` — typed API client (env-driven base URL, JWT header).
- `lib/useEvents.ts` — reconnecting WebSocket hook; `notifyBrowser()` for native notifications.
- Pages under `app/`; shared components under `components/`. Tailwind with the glassmorphism theme (`glass-card`, `neonRed/Yellow/Green` colors in `tailwind.config.js`).

## Running tests

```bash
cd backend
.venv\Scripts\python -m pytest tests -v
```
