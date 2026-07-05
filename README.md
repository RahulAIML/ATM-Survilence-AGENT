# AwareX

**Memory-Augmented Multi-Agent Autonomous Surveillance Intelligence Platform**

AwareX is not merely an object detection system. It is an autonomous AI-powered surveillance intelligence platform that **observes, understands, remembers, reasons, predicts, explains, recommends, reports, and alerts** — built as a B.Tech Final Year Project (Data Science & AI) with publishable research value.

![Python](https://img.shields.io/badge/Python-3.11+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688) ![Next.js](https://img.shields.io/badge/Next.js-14-black) ![YOLOv8](https://img.shields.io/badge/YOLOv8-ByteTrack-orange) ![LangGraph](https://img.shields.io/badge/LangGraph-11%20agents-purple) ![License](https://img.shields.io/badge/license-MIT-green)

---

## Why AwareX is different

| Conventional CCTV analytics | AwareX |
|---|---|
| Analyzes each frame independently | **Temporal memory** — tracks histories, dwell times, event timelines across minutes |
| Black-box "alert" | **Explainable Threat Index** — every point of the score is attributable to a weighted, time-decayed event |
| Fixed rules | **11 cooperating LangGraph agents** with Gemini-powered reasoning, prediction and SOP-grounded recommendations |
| Costly LLM on every frame | **Selective attention** — cheap detectors run continuously; the LLM is invoked only when the Threat Index crosses a threshold |
| Privacy afterthought | Faces are **blurred before** frames are stored or sent to the cloud LLM |

## Core capabilities

- **Inputs:** webcam, uploaded/recorded video, RTSP streams, HTTP/IP cameras (e.g. phone IP Webcam), multiple cameras concurrently
- **Vision:** YOLOv8 detection + ByteTrack tracking, pose-based fall detection, fire/smoke (heuristic + optional custom weights), weapon proxies, crowd density, loitering, running, abandoned objects, restricted-zone intrusion, scene classification, face blurring
- **Intelligence:** 11-agent LangGraph workflow (Vision Analyst → Temporal Memory → Context → Threat Assessment → Knowledge Retrieval (ChromaDB RAG over SOPs) → Reasoning (Gemini) → Prediction → Response Planning → Report → Notification → Dashboard)
- **Outputs:** real-time dashboard (live MJPEG, threat gauge, timeline), PDF incident reports, e-mail / Twilio WhatsApp / browser alerts, natural-language search & incident Q&A, analytics
- **Engineering:** FastAPI + SQLAlchemy 2 (SQLite→PostgreSQL-ready), Pydantic v2, JWT auth (optional enforcement), audit logs, structured logging, pytest suite, Docker

## Quick start

### Prerequisites
- Python 3.11+ · Node 18+ · a free [Gemini API key](https://aistudio.google.com/apikey) *(optional — without it AwareX degrades to rule-based reasoning)*

### Backend
```bash
cd backend
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt
copy .env.example .env                                # add your GEMINI_API_KEY
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** → Launch Command Center.
API docs: **http://localhost:8000/docs**.

### Docker (one command)
```bash
docker-compose up --build
```

## First demo (2 minutes)

1. Go to **Cameras** → add a camera (`webcam` / index `0`) → **START**, or **upload a video file** and start it.
2. Watch the **Dashboard**: live annotated feed, event timeline, Threat Index gauge.
3. Trigger events (linger in frame 60s → *loitering*; leave a backpack → *abandoned object*).
4. When the Threat Index crosses the threshold, the 11-agent workflow fires: an incident appears with reasoning, prediction and SOP-grounded recommendations.
5. Open the incident → inspect the **explainable threat breakdown**, the **agent trace**, ask *"Why was this classified HIGH?"*, download the **PDF report**.
6. Try **Search**: "show all abandoned bag incidents", "summarize today's incidents".

## Documentation

| Doc | Contents |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | System, agent-workflow and sequence diagrams |
| [docs/INSTALLATION.md](docs/INSTALLATION.md) | Detailed setup, configuration reference |
| [docs/API.md](docs/API.md) | Full REST/WS API reference |
| [docs/DATABASE.md](docs/DATABASE.md) | ER diagram, schema, PostgreSQL migration |
| [docs/USER_MANUAL.md](docs/USER_MANUAL.md) | Operator guide for every screen |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | Codebase tour, extension points |
| [docs/TESTING.md](docs/TESTING.md) | Test suite and manual test plans |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | Docker, Vercel + Render deployment |
| [docs/RESEARCH.md](docs/RESEARCH.md) | Research contributions, evaluation methodology, future scope |

## Project structure

```
backend/app/
├── agents/        # 11-agent LangGraph workflow
├── api/v1/        # versioned REST API (auth, cameras, streams, incidents, search, system)
├── core/          # config, logging, security
├── cv/            # detector registry: YOLO+ByteTrack, pose, fire, privacy, annotation
├── db/            # SQLAlchemy models (8 tables)
├── events/        # WebSocket event bus
├── llm/           # Gemini client (google-genai) with graceful fallback
├── memory/        # temporal memory + behaviour analytics
├── notifications/ # email / WhatsApp / browser
├── rag/           # ChromaDB knowledge base + 8 SOP documents
├── reports/       # PDF generation
├── services/      # incident orchestration, NL search
├── threat/        # explainable dynamic threat engine
└── video/         # camera pipelines (webcam/file/RTSP/IP) + MJPEG streaming
frontend/app/      # Next.js 14: dashboard, cameras, history, incident detail, search, analytics
```

## Default credentials (development)

`admin@example.com` / `admin1234` — auth is **not enforced** by default (`AUTH_ENABLED=false`); enable it in `.env` for production.

---

*AwareX — Final Year Project, B.Tech Data Science & Artificial Intelligence.*
