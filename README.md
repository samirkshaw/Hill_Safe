# HillSafe (PENELOPE) — Flash-Flood Prediction & Early-Warning Platform

<div align="center">

**"Data today. Safer tomorrows."**  
*Pillars: Predict · Prepare · Protect*

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js 14](https://img.shields.io/badge/Next.js-14.2-black.svg?logo=next.js&logoColor=white)](https://nextjs.org)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg?logo=python&logoColor=white)](https://python.org)
[![LightGBM](https://img.shields.io/badge/LightGBM-4.3+-brightgreen.svg)](https://lightgbm.readthedocs.io)
[![MapLibre GL JS](https://img.shields.io/badge/MapLibre-4.1-blueviolet.svg?logo=maplibre&logoColor=white)](https://maplibre.org)
[![PostGIS](https://img.shields.io/badge/PostGIS-16--3.4-336791.svg?logo=postgresql&logoColor=white)](https://postgis.net)

</div>

**HillSafe / PENELOPE** is an AI-powered flash-flood prediction, geospatial risk mapping, safe-evacuation routing, and multi-channel early-warning platform engineered specifically for steep mountain catchments across the Himalayas and Western Ghats.

---

## Core Product Pipeline

```text
Multi-Source Ingestion ──▶ Terrain & Feature Engineering ──▶ Multi-Horizon ML Scoring ──▶ Geospatial Risk & Routing ──▶ Multi-Channel Early Alerts
```

1. **Multi-Source Hydro-Meteorological Ingestion:**
   - **Open-Meteo Weather API:** Hourly precipitation, rain, showers, surface pressure, and multi-depth soil moisture (`0-1cm`, `1-3cm`, `3-9cm`, `9-27cm`).
   - **Open-Meteo Flood API (GloFAS):** Daily river discharge ($m^3/s$), mean/median/max bounds, and discharge anomaly percentiles.
   - **Open-Meteo Elevation / SRTM DEM:** Digital elevation sampling, slope gradient, aspect, flow accumulation, and Topographic Wetness Index (TWI).
   - **OpenStreetMap / Survey Gazettes:** 600+ seeded settlements, bridges, treks, tourist spots, and high-elevation relief shelters across 3 mountain basins.
   - **IoT River Gauges:** Authenticated ingest (`POST /api/v1/sensors/readings` with optional HMAC `X-Signature` verification) plus an explicit simulator (`POST /api/v1/sensors/simulate-surge`) tagged with `source="simulated"` and UI `[SIM]` badges.

2. **Processing & Feature Engineering:**
   - 7-day Antecedent Precipitation Index (API) with exponential decay ($\lambda = 0.85$).
   - Horn's Algorithm for digital elevation slope gradients.
   - Surface & subsurface soil saturation ratios relative to field capacity.

3. **AI / ML Prediction & Honesty:**
   - **LightGBM Classifier:** Primary 15-feature tabular model for multi-horizon risk scoring (`1h`, `3h`, `6h`, `24h`) — benchmarked at ROC-AUC **0.9988**, PR-AUC **0.9903**, F1 **0.9818**, Brier **0.0019**.
   - **Random Forest Baseline:** Tabular benchmark model (ROC-AUC **0.9999**, PR-AUC **0.9982**).
   - **Hydrology Sequence LSTM:** Pure-NumPy inference / PyTorch-trainable sequence model over 24-hour trajectories.
   - **Transparency First:** Because open public datasets lack standardized ground-truth flash-flood sensor labels, all training labels use documented hydro-meteorological proxy thresholds (IMD heavy rain $\ge 64.5\text{ mm}$ + GloFAS $\ge 92\text{nd}$ percentile + soil saturation) and every UI/API output carries an official IMD/CWC/NDMA advisory disclaimer.

4. **Risk Mapping, Vector Tiles & Safe Routing:**
   - 4-Tier Hazard Mapping: **Low (<25%)**, **Moderate (25–55%)**, **High (55–80%)**, and **Very High (≥80%)**.
   - Binary **Mapbox Vector Tiles (MVT)** (`/api/v1/map/tiles/{z}/{x}/{y}.mvt`) via PostGIS `ST_AsMVT` or pure-Python protobuf encoder fallback, plus ETag-cached GeoJSON endpoints.
   - NetworkX hazard-penalized evacuation routing (`/api/v1/routing/safe`) avoiding flooded segments and connecting settlements to higher-elevation relief shelters.
   - Plain-language bilingual (`en` / `hi`) tourist safety advisories (`/api/v1/tourist/advice`).

5. **Multi-Channel Early Alerts & Graceful Degradation:**
   - Supports **Twilio SMS**, **Telegram Bot**, **SMTP Email**, **Webhooks**, and **In-App WebSockets / SSE**.
   - Unconfigured providers never crash startup or falsely report delivery; they log `skipped_unconfigured` in the `alert_deliveries` audit trail.

---

## Stack & Architecture

- **Frontend (`apps/web`):** Next.js 14 (App Router, strict TypeScript), Tailwind CSS, MapLibre GL JS, TanStack Query, Zustand, Framer Motion, Lucide Icons, English & Hindi (`en`/`hi`) message bundles, PWA manifest.
  - `/` — Glassmorphic Hero Landing & Interactive 3D MapLibre Risk Map
  - `/admin` — Super Admin Warning Intelligence Portal (`Where` · `When` · `Why` causal AI & evacuation milestones)
  - `/design` — VisionOS-inspired Glass Design System showcase
- **Backend (`apps/api`):** FastAPI (Python 3.11, Pydantic v2), SQLAlchemy 2.0 + Alembic (PostgreSQL 16 + PostGIS with automatic SQLite fallback), Redis 7 cache/pub-sub fallback, APScheduler background daemon, WebSockets & SSE live risk streaming.
- **ML Engine (`ml`):** LightGBM, Scikit-Learn, NumPy/PyTorch LSTM, Joblib, MLflow-lite JSON metrics registry (`ml/models/`).
- **Infrastructure (`infra`, `docker-compose.yml`):** Docker Compose (PostGIS, Redis, FastAPI API, Background Worker, Next.js Web, Nginx reverse proxy).

---

## Repository Structure

```text
Hill_Safe/
├── apps/
│   ├── api/                  # FastAPI backend, auth/RBAC, ingestion, geospatial & routes
│   │   ├── alerts/           # Multi-channel alert dispatcher
│   │   ├── auth/             # JWT + Argon2/PBKDF2 auth & RBAC dependencies
│   │   ├── geospatial/       # Risk roll-up engine, MVT encoder, NetworkX safe routing, SSE bus
│   │   ├── ingestion/        # Open-Meteo, GloFAS, terrain DEM, OSM seeds, APScheduler
│   │   ├── routes/           # REST, WebSocket, SSE, Admin, Tourist & ML endpoints
│   │   └── tests/            # Pytest API, Auth, Ingestion, Geospatial & Admin suites
│   └── web/                  # Next.js 14 frontend (Vercel-ready)
│       ├── public/           # Hero imagery, PWA manifest, SVG icon
│       └── src/              # App Router pages (/, /admin, /design), components, lib, messages
├── app/sim/                  # CLI river-gauge simulator (python -m app.sim.sensors)
├── ml/                       # Feature engineering, proxy labels, LSTM, LightGBM & predictor
├── alembic/                  # Database migrations for PostgreSQL + PostGIS
├── docs/                     # Architecture, API Reference, ML Methodology & Operations guides
├── infra/                    # Dockerfiles & Nginx reverse proxy config
├── docker-compose.yml        # Full-stack container orchestration
├── Makefile                  # Unified dev / test / seed / ingest / train workflow
└── .env.example              # Environment template
```

---

## Quickstart

### Option A: Full Stack with Docker Compose
```bash
cp .env.example .env
make dev
```
Endpoints:
- **Frontend (via Nginx / Direct):** `http://localhost` or `http://localhost:3000`
- **FastAPI Swagger Docs:** `http://localhost:8000/docs`
- **Admin Command Portal:** `http://localhost:3000/admin`

### Option B: Local Run (Without Docker — Zero-Dependency SQLite Fallback)

```bash
# 1. Create Python 3.11 virtual environment & install backend deps
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r apps/api/requirements.txt

# 2. Seed database with 3 mountain basins, >=200 locations each, and demo accounts
python -m apps.api.seed

# 3. Start FastAPI Backend
python -m uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 --reload

# 4. In a new terminal, start Next.js Frontend
cd apps/web
npm install
npm run dev
```

---

## Deployment (Vercel + Backend)

1. **Frontend on Vercel (`apps/web`):**
   - Import the repository in [Vercel](https://vercel.com/new) and set **Root Directory** to `apps/web`.
   - Framework Preset is automatically detected as **Next.js** (see `apps/web/vercel.json`).
   - Configure environment variables in Vercel:
     - `NEXT_PUBLIC_API_URL` — Public HTTPS URL of your FastAPI backend (e.g. `https://hillsafe-api.onrender.com`)
     - `NEXT_PUBLIC_WS_URL` — Public WSS URL (e.g. `wss://hillsafe-api.onrender.com/api/v1/ws`)
     - `NEXT_PUBLIC_MAP_STYLE` — MapLibre style URL (defaults to CARTO Dark Matter)
2. **Backend (`apps/api` + `ml`):**
   - Deploy using `infra/docker/Dockerfile.api` on **Render**, **Railway**, **Fly.io**, or any Docker host (supports persistent APScheduler, WebSockets, SSE, and PostGIS).

---

## Verification & Tests

Run the full backend, geospatial, auth, ingestion, and ML test suite (**56 automated tests**):

```bash
# Backend & ML test suite (56 tests):
python -m pytest apps/api/tests ml/tests -v

# Skip live Open-Meteo network smoke test in offline CI:
SKIP_LIVE_TESTS=true python -m pytest apps/api/tests ml/tests -v

# Frontend lint & production build verification:
cd apps/web
npm run lint
npm run build
```

Retrain ML models & refresh MLflow-lite JSON reports:
```bash
python -m ml.train
```

---

## Demo Accounts & RBAC Roles

PENELOPE enforces JWT Role-Based Access Control (15m access tokens + 7d httpOnly refresh cookies). All seeded demo accounts use password `Penelope@2026!`:

| Role | Email | Name | Organization / Scope |
|---|---|---|---|
| **Citizen** | `citizen@penelope.org` | Aarav Sharma | Chamoli Resident Union |
| **Tourist** | `tourist@penelope.org` | Elena Rostova | Himalayan Trekking Expedition |
| **Authority** | `authority@penelope.org` | Dr. Rajeshwar Pant | Uttarakhand SDMA |
| **Responder** | `responder@penelope.org` | Cdr. Vikram Rathore | NDRF 8th Battalion |
| **NGO** | `ngo@penelope.org` | Priyanka Nair | SEEDS Disaster Relief |
| **Admin** | `admin@penelope.org` | System Admin | PENELOPE Operations |
| **Super Admin** | `tripambiswas007@gmail.com` | Tripam Biswas | National Early Warning Directorate (`/admin`) |

---

## Seeded Catchment Regions

1. **Uttarakhand-Chamoli (`226+` locations):** Alaknanda and Rishi Ganga catchments (Joshimath, Raini, Tapovan, Mana, Helang, Badrinath, Valley of Flowers).
2. **Himachal-Kullu (`202+` locations):** Upper Beas, Parvati, and Tirthan catchments (Manali, Kasol, Manikaran, Tosh, Malana, Jibhi, Banjar).
3. **Kerala-Wayanad (`202+` locations):** Western Ghats Kabini and Chaliyar basins (Meppadi, Chooralmala, Mundakkai, Vythiri, Kalpetta, Attamala).

---

## Documentation

- [Architecture & Engineering Specification](docs/ARCHITECTURE.md)
- [REST, WebSocket & SSE API Reference](docs/API_REFERENCE.md)
- [ML Methodology & Model Honesty](docs/ML_METHODOLOGY.md)
- [Operations & Deployment Guide](docs/OPERATIONS_AND_DEPLOYMENT.md)
