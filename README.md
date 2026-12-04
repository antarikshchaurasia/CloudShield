# CloudShield

> **Intelligent Cloud Security, Monitoring and Auto-Remediation Platform (CSPM)**  
> *Capstone Project (5 Members, 1 Month, ₹0 Mandatory Cloud Spend)*

CloudShield continuously monitors cloud infrastructure, detects misconfigurations and threats, triages security findings, and manages approval-gated remediation — giving security teams a unified pane of glass over their cloud estate.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Team & Responsibilities](#team--responsibilities)
- [Backend & Database Architecture (Member 1)](#backend--database-architecture-member-1)
- [Frontend (Member 2)](#frontend-member-2)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)

---

## Overview

| Feature | Detail |
|---|---|
| **Stack** | React 18 + Vite (frontend) · FastAPI + SQLAlchemy 2.0 + Alembic (backend) |
| **Database** | PostgreSQL 16 with automatic SQLite (`PRAGMA foreign_keys=ON`) failover |
| **Auth** | Bcrypt + HS256 JWT, RBAC (`admin` / `operator`) |
| **Design** | Cyber-dark theme, Tailwind CSS, fully responsive |

---

## Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                         CloudShield                         │
│                                                             │
│  ┌──────────────┐          ┌─────────────────────────────┐  │
│  │   Frontend   │◄──JWT───►│      FastAPI Backend        │  │
│  │  React 18    │   REST   │  Auth · RBAC · Resources    │  │
│  │  Vite · TW   │          │  Incidents · Findings       │  │
│  └──────────────┘          │  Remediation Queue · Audit  │  │
│                            └──────────────┬──────────────┘  │
│                                           │ SQLAlchemy 2.0  │
│                               ┌───────────▼───────────┐     │
│                               │ PostgreSQL 16 / SQLite│     │
│                               └───────────────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

---

## Team & Responsibilities

| Member | Role | Primary Deliverables |
|--------|------|----------------------|
| **Member 1** | Backend & Database Architect | FastAPI gateway, 7-entity SQLAlchemy ORM, FK cascades, JWT/RBAC, Alembic, PG/SQLite failover, seed runner |
| **Member 2** | Frontend & UI/UX Engineer | React SPA, Tailwind design system, Auth context, Dashboard, Incident triage UI |
| **Member 3** | Cloud Security & Policy Specialist | PyYAML security engine, OWASP compliance rules |
| **Member 4** | Telemetry Monitoring & Simulation | Instrumented test-app, Prometheus alerts, incident deduplication |
| **Member 5** | DevOps, Remediation & QA | Allowlisted remediation execution engine, Docker Compose |

---

## Backend & Database Architecture (Member 1)

All backend & database code lives under `backend/` and `alembic.ini` (see [`docs/database-architecture.md`](docs/database-architecture.md)):

- **Week 1:** Architecture & SRS docs (`docs/`), 7-entity ORM models (`backend/app/models/models.py`), FastAPI health & version probes (`/api/health`, `/api/version`).
- **Week 2:** Bcrypt password hashing, HS256 JWT tokens, RBAC guards (`get_current_user`, `require_admin`), Resources API (`/api/resources`), base `seed.py`.
- **Week 3:** REST endpoints for `/api/incidents`, `/api/findings`, `/api/remediation` approval queue, `/api/audit-logs`; `PRAGMA foreign_keys=ON`, `ON DELETE CASCADE` / `SET NULL`, and atomic `transactional()` rollback safety.
- **Week 4:** Alembic initial migration (`backend/alembic/versions/001_initial_schema.py`), PostgreSQL-to-SQLite dynamic failover (`initialize_engine_with_fallback`), zero-leak session tracking (`get_db` / `managed_session`), GROUP BY SQL aggregations (`backend/app/services/db_metrics_service.py`), `/api/health/db`, and 120-metric batch seeding.

---

## Frontend (Member 2)

All frontend code lives under `frontend/`:

- **Stack:** React 18, Vite 5, React Router 6, Tailwind CSS 3, Recharts 2, Axios, Lucide React.
- **Weeks 1–2:** Responsive shell (`Navbar`, `Sidebar`), `AuthContext` JWT interceptor, 1-click demo login, and base KPI dashboard.
- **Week 3:** `IncidentsPage` triage workspace, `SecurityFindingsPage` & `SecurityPosturePage` Recharts views, `RemediationPage` 5-stage approval workflow + `DiffViewerModal`, `MonitoringPage`, `ResourcesPage`, and `AuditLogsPage`.
- **Week 4:** `ThemeContext` dark/light mode persistence, mobile drawer navigation, CSS animations (`fadeIn`/`slideUp`), `ToastNotification` viewport, `ErrorBoundary`, `ReportsPage`, and `SettingsPage` threshold sliders.

---

## Cloud Security & Policy Engine (Member 3)

All static OWASP/CIS YAML compliance scanning, baseline manifests, config diffing, and finding sync live under [`security-rules/`](security-rules/) and [`backend/app/services/scanner_service.py`](backend/app/services/scanner_service.py):

- **Declarative Policy Catalog (`security-rules/policies.yaml`):** Defines `SEC-001` through `SEC-005` covering public storage access, AES-256 encryption at rest, wildcard IAM permissions, `0.0.0.0/0` sensitive port ingress (`22/3389/5432`), and privileged container specs.
- **Sample Manifests (`security-rules/samples/`):** Hardened reference (`safe_reference.yaml`), live scan target (`target_infrastructure.yaml`), and vulnerable restore snapshot (`unsafe_backup.yaml`).
- **PyYAML Scanner & Diff Engine (`scanner_service.py`, `/api/findings/scan`, `/reset-sample`, `/policies`, `/diff`):** Supports DB finding upsert, closed-loop resolution after remediation patches, unified reference diffing, and crash-resilient handling of malformed YAML or null config blocks.

## Getting Started

### Prerequisites

- Python ≥ 3.11
- Node.js ≥ 18
- PostgreSQL 16 (optional — automatically falls back to local SQLite)

### 1. Backend & Database

```bash
pip install -r backend/requirements.txt
alembic upgrade head
python backend/app/seed.py
python -m uvicorn backend.app.main:app --port 8000 --reload
pytest backend/tests -v
```

Seeded demo accounts:

| Email | Password | Role |
|-------|----------|------|
| `admin@cloudshield.local` | `Admin@123` | admin |
| `operator@cloudshield.local` | `Operator@123` | operator |

### 2. Frontend

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

---

## Environment Variables

Copy `.env.example` to `.env` (and `frontend/.env.example` to `frontend/.env`):

```env
DATABASE_URL=sqlite:///./cloudshield.db
SECRET_KEY=cloudshield-super-secret-jwt-key-replace-in-production-2026
ACCESS_TOKEN_EXPIRE_MINUTES=1440
VITE_API_BASE_URL=http://localhost:8000
```

---

## Telemetry Monitoring, Simulation & Evaluation (Member 4)

All telemetry simulation, Prometheus alert rules, incident deduplication, and MTTD benchmarking live in:

- **Instrumented Test Microservice (`test-app/app.py`):** Runs on port `8001` with `/health`, `/metrics`, `/simulate/status`, `/simulate/failure`, `/fail/cpu`, `/fail/memory`, and `/simulate/recover`.
- **Prometheus & Alert Rules (`monitoring/`):** `prometheus.yml` (`5s` scrape interval) and `alert_rules.yml` (`ApplicationUnavailable`, `HighCPUUtilization`, `HighMemoryUtilization`, `HighErrorRate`, `HighRequestLatency`).
- **Deduplication Engine & Monitoring API:** `backend/app/services/monitoring_service.py` and `backend/app/api/monitoring.py` (`/api/monitoring/summary`, `/collect`, `/simulate`, `/webhook`).
- **Benchmark Harness (`scripts/run_evaluation.py`):** Evaluates MTTD and fingerprint deduplication ratio into `docs/evaluation-results.md`.

```bash
# Run monitored microservice on port 8001
python test-app/app.py

# Run Member 4 telemetry & deduplication benchmark
python scripts/run_evaluation.py
```

---

## DevOps, Allowlisted Remediation & CI/CD (Member 5)

All container orchestration, safe auto-remediation execution, QA integration suites, and CI/CD pipelines live in:

- **Multi-Container Orchestration (`compose.yaml`, `Dockerfiles`):** Single-command stack orchestrating `postgres`, `prometheus`, `test-app`, `backend`, and Nginx `frontend` with healthchecks.
- **Allowlisted Remediation Engine (`remediation/actions.py` & `backend/app/services/remediation_service.py`):** Enforces `ACTION_REGISTRY` allowlist (`RESTART_TEST_APP`, `FIX_SEC_001`..`005`), admin approval/execute gate (`POST /api/remediation/{job_id}/execute`), and closed-loop post-action verification.
- **CI/CD & QA Suite (`.github/workflows/ci.yml`, `scripts/run_tests.py`, `backend/tests/test_integration_workflows.py`):** Automated Pytest validation, Vite production build checks, and `docker compose config` verification.

```bash
# Single-command Docker stack boot
docker compose up --build -d

# Run full QA suite with isolated SQLite fallback
python scripts/run_tests.py
```
