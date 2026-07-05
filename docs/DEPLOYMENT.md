# AwareX — Deployment Guide

## Option 1 — Docker (recommended for demos & LAN)

```bash
docker-compose up --build
```
- Backend: `http://<host>:8000` · Frontend: `http://<host>:3000`
- Data persists in named volumes `awarex_data` / `awarex_media`.
- Set real secrets in `backend/.env` before building. For a different API host, pass the build arg: `docker-compose build --build-arg NEXT_PUBLIC_API_URL=https://api.example.com frontend`.

## Option 2 — Vercel (frontend) + Render/Railway (backend)

### Backend on Render

**Option A — free tier (time-boxed demos, e.g. an exam period):**
1. Dashboard → **New → Blueprint** → connect `RahulAIML/ATM-Surveillance--AGENT` → Render reads [render.yaml](../render.yaml) and provisions `awarex-backend` on `plan: free`.
2. Fill in the prompted secrets: `GEMINI_API_KEY`, `ADMIN_PASSWORD` (SMTP/Twilio optional).
3. Apply. First build takes ~5–8 min.
4. Trade-offs already baked into the blueprint: `ENABLE_POSE_DETECTOR=false` and `FRAME_ANALYSIS_INTERVAL=10` cut RAM/CPU use; the Dockerfile installs CPU-only torch to keep the image small. **No persistent disk** on the free plan — the SQLite DB and saved media reset every time the service spins down (after 15 min idle) and wakes back up. Fine for a live demo; not for anything you need to keep.
5. Cold start after sleep takes 30–60s on the next request.

**Option B — paid, persistent (production):**
1. New **Web Service** → connect the repo → root dir `backend` → environment **Docker**.
2. Instance: `standard` plan or higher, at least 2 GB RAM (YOLO CPU inference + ChromaDB + pose detector).
3. Environment variables: everything from `.env.example` (at minimum `GEMINI_API_KEY`, `JWT_SECRET`, `AUTH_ENABLED=true`, `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`).
4. Add a **persistent disk** mounted at `/app/data` (uncomment/re-add the `disk:` block in `render.yaml`, or configure it in the dashboard) so incidents and snapshots survive restarts.
5. Note: webcam sources don't exist in the cloud — use RTSP/HTTP sources or uploaded videos.

### Frontend on Vercel
1. Import repo → root dir `frontend` → framework Next.js (auto).
2. Env var: `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`.
3. Deploy.

### PostgreSQL (production database)
Provision Render/Railway PostgreSQL → set `DATABASE_URL=postgresql+psycopg2://...` → add `psycopg2-binary` to `requirements.txt`. Tables auto-create on first boot.

## Production hardening checklist

- [ ] `AUTH_ENABLED=true`, strong `JWT_SECRET`, changed admin password
- [ ] `DEBUG=false` (JSON structured logs)
- [ ] `CORS_ORIGINS` restricted to the real frontend origin
- [ ] HTTPS termination (Render/Vercel provide it; self-hosted → nginx/caddy)
- [ ] PostgreSQL + regular backups; media dir on durable storage
- [ ] Rate limiting at the proxy for `/api/v1/analysis/*` (LLM cost control)
- [ ] Keep `PRIVACY_FACE_BLUR=true` unless you have a documented lawful basis
