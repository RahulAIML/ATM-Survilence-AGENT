# AwareX — User Manual (Operator Guide)

## Screens

### Dashboard (`/dashboard`)
- **Feed toggle** — *Browser Webcam* (manual "ANALYZE SCENE" single-frame analysis) or *Managed Cameras* (live annotated MJPEG from a running backend pipeline).
- **Threat Index gauge** — live 0–100 score with LOW/MEDIUM/HIGH/CRITICAL bands.
- **Event Timeline** — behaviour events streaming in real time (loitering, running, abandoned object, zone intrusion, crowd, weapon/fire/fall).
- **Threat Card** — the latest incident's summary, agent reasoning, predicted next events and recommended actions.
- **Recent Incidents** — click any entry to open the full incident record.
- Browser notifications fire for HIGH/CRITICAL alerts (allow notifications when prompted).

### Cameras (`/cameras`)
- Register webcams (device index), RTSP streams, HTTP/IP cameras (phone IP Webcam app URL) or video file paths.
- **Upload video file** — registers it as a camera; press START to analyze it like a live feed.
- START/STOP controls per camera; a green pulse = pipeline running.

### History (`/history`)
- Filter by threat level, see snapshots, open details, download the **PDF report** per incident.

### Incident detail (`/incident/{id}`)
- Evidence snapshot (faces blurred), summary, reasoning, prediction, recommended actions, SOPs consulted.
- **Explainable Threat Breakdown** — exactly which events contributed how many points, with decay.
- **Event timeline** — the 10 minutes leading up to the incident.
- **Multi-Agent Trace** — what each of the 11 agents concluded.
- **Ask about this incident** — e.g. *"Why was this classified as HIGH risk?"*

### Search (`/search`)
Plain-English queries: *"show all abandoned bag incidents"*, *"weapon detections this week"*, *"summarize today's incidents"*. Queries asking for a summary also return an AI answer.

### Analytics (`/analytics`)
Totals, incidents by level, top behaviour events, 14-day trend, active cameras.

## Understanding threat levels

| Level | Score | Meaning |
|---|---|---|
| LOW | < 15 | Normal activity |
| MEDIUM | 15–39 | Noteworthy (loitering, running, crowd forming) |
| HIGH | 40–69 | Dispatch attention (abandoned object, intrusion, fall) — email/WhatsApp alerts fire |
| CRITICAL | ≥ 70 | Emergency (weapon, fire, fight combinations) — all alerts fire |

Weights and thresholds are configurable (Settings API / `config/threat_weights.json`).

## Login

Auth is off by default for demos. When enabled (`AUTH_ENABLED=true`), sign in with your account; the seeded admin is `admin@example.com` / `admin1234` (change it!). Roles: **viewer** (read), **operator** (manage cameras/config), **admin** (manage users).
