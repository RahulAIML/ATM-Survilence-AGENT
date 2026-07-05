# AwareX — Installation Guide

## Requirements

| Component | Version |
|---|---|
| Python | 3.11 – 3.13 |
| Node.js | 18+ |
| RAM | 8 GB recommended (YOLO on CPU) |
| GPU | Optional — ultralytics auto-uses CUDA if available |

## 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # then edit .env
uvicorn app.main:app --reload
```

On first detection run, ultralytics downloads `yolov8n.pt` and `yolov8n-pose.pt` (~13 MB total) automatically.

## 2. Frontend

```bash
cd frontend
npm install
npm run dev          # http://localhost:3000
```

Set the API location in `frontend/.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 3. Docker

```bash
docker-compose up --build
```

## Configuration reference (backend/.env)

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | *(empty)* | Enables LLM reasoning/prediction/search. Empty → rule-based fallback |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model id |
| `DATABASE_URL` | SQLite in `backend/data/` | Set a `postgresql+psycopg2://...` URL for PostgreSQL |
| `AUTH_ENABLED` | `false` | `true` enforces JWT on mutating routes |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | `admin@example.com` / `admin1234` | Seeded admin account |
| `SMTP_USER` / `SMTP_PASS` / `ALERT_EMAIL_TO` | *(empty)* | Email alerts (Gmail app-password works) |
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_WHATSAPP_TO` | *(empty)* | WhatsApp sandbox alerts |
| `YOLO_WEIGHTS` | `yolov8n.pt` | Swap for `yolov8s.pt` etc. for better accuracy |
| `FIRE_WEIGHTS` / `WEAPON_WEIGHTS` | *(empty)* | Optional custom-trained model paths |
| `DETECTION_CONFIDENCE` | `0.35` | Detector confidence threshold |
| `FRAME_ANALYSIS_INTERVAL` | `5` | Run detectors every Nth frame |
| `PRIVACY_FACE_BLUR` | `true` | Blur faces before storage/LLM |
| `INCIDENT_THREAT_THRESHOLD` | `30` | Threat Index that triggers the agent workflow |
| `INCIDENT_COOLDOWN_SECONDS` | `45` | Min gap between auto-incidents per camera |
| `LOITER_SECONDS` | `60` | Loitering threshold |
| `ABANDONED_SECONDS` | `30` | Abandoned-object threshold |
| `RUNNING_SPEED_PX_S` | `250` | Running speed threshold (px/s) |
| `CROWD_DENSITY_THRESHOLD` | `8` | People count that flags a crowd |

## Camera sources

| Type | Source value | Example |
|---|---|---|
| `webcam` | device index | `0` |
| `file` | absolute path (or use the upload button) | `C:\videos\lobby.mp4` |
| `rtsp` | RTSP URL | `rtsp://user:pass@192.168.1.10:554/stream1` |
| `http` | MJPEG/HTTP URL (phone "IP Webcam" app) | `http://192.168.1.5:8080/video` |

## Troubleshooting

- **`cannot open source`** — verify the device index/URL; try the URL in VLC first.
- **Slow on CPU** — raise `FRAME_ANALYSIS_INTERVAL` to 10–15, keep `yolov8n`.
- **LLM disabled warning** — set `GEMINI_API_KEY` in `backend/.env` and restart.
- **CORS errors** — add your frontend origin to `CORS_ORIGINS`.
