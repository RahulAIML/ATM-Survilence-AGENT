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
1. New **Web Service** → connect the repo → root dir `backend` → environment **Docker**.
2. Instance: at least 2 GB RAM (YOLO CPU inference).
3. Environment variables: everything from `.env.example` (at minimum `GEMINI_API_KEY`, `JWT_SECRET`, `AUTH_ENABLED=true`, `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`).
4. Add a **persistent disk** mounted at `/app/data` and `/app/media` (or accept ephemeral media).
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
