<div align="center">

# 🛡️ CloudShield

### Intelligent Cloud Security, Telemetry Monitoring & Closed-Loop Auto-Remediation Platform

[![CI/CD Pipeline](https://github.com/antarikshchaurasia/CloudShield/actions/workflows/ci.yml/badge.svg)](https://github.com/antarikshchaurasia/CloudShield/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16%20%7C%20SQLite-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Prometheus](https://img.shields.io/badge/Prometheus-v2.51.0-E6522C?logo=prometheus&logoColor=white)](https://prometheus.io/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Pytest 47 Passed](https://img.shields.io/badge/Tests-47%20Passed-success?logo=pytest&logoColor=white)](#testing-ci--empirical-evaluation)
[![Cloud Spend](https://img.shields.io/badge/Mandatory%20Cloud%20Spend-%E2%82%B90%20(Local--First)-success)](#)

*A unified, local-first DevSecOps & CSPM control plane combining real-time Prometheus telemetry, PyYAML OWASP policy scanning (`SEC-001`–`SEC-005`), fingerprint-deduplicated incident triage, two-person RBAC allowlisted remediation, and tamper-evident audit trails.*

[Architecture](#system-architecture) • [Quickstart](#quickstart) • [Team & Modules](#team-division--module-ownership) • [Demo Scenarios](#live-demonstration-scenarios) • [Security & Remediation](#security-policies--allowlisted-remediation) • [API](#api-overview) • [Testing & Benchmarks](#testing-ci--empirical-evaluation)

</div>

---

## Table of Contents

1. [Overview & Key Innovations](#overview--key-innovations)
2. [System Architecture](#system-architecture)
3. [Team Division & Module Ownership](#team-division--module-ownership)
4. [Technology Stack](#technology-stack)
5. [Quickstart](#quickstart)
6. [Pre-Seeded Accounts & RBAC](#pre-seeded-accounts--rbac)
7. [Security Policies & Allowlisted Remediation](#security-policies--allowlisted-remediation)
8. [Live Demonstration Scenarios](#live-demonstration-scenarios)
9. [API Overview](#api-overview)
10. [Testing, CI & Empirical Evaluation](#testing-ci--empirical-evaluation)
11. [Repository Structure](#repository-structure)
12. [Documentation Index](#documentation-index)

---

## Overview & Key Innovations

Modern cloud operations suffer from fragmented tooling—telemetry lives in one dashboard, IaC compliance scanners in another, alert triage in a third, and remediation relies on ad-hoc scripts without closed-loop verification or auditability.

**CloudShield** consolidates the complete **Detect → Deduplicate → Approve → Remediate → Verify → Audit** lifecycle into a zero-spend, Dockerized and local-first platform built by a 5-member engineering team:

- **Continuous Telemetry & Fingerprint Deduplication:** Scrapes live health, CPU, memory, HTTP error counters, and request latency from the instrumented microservice (`test-app`, port `8001`) via Prometheus & `/api/monitoring/collect`. Applies threshold rules and deterministic incident fingerprinting (`<RuleName>:<resource_id>`)—delivering **96.0% alert storm suppression** during sustained outages.
- **Crash-Resilient IaC Policy Engine (`SEC-001`–`SEC-005`):** Evaluates cloud YAML manifests against OWASP Top 10 & CIS benchmarks (`security-rules/policies.yaml`), handles malformed YAML / null sections gracefully without server crashes, computes unified reference diffs (`/api/findings/diff`), and auto-resolves fixed findings on repeat scans.
- **Zero-Privilege-Escalation Allowlisted Remediation:** Prohibits arbitrary shell execution (`RM_RF_ROOT_SHELL` returns HTTP `400`). Every fix must map to an allowlisted Python handler in `remediation/actions.py` (`ACTION_REGISTRY`) and pass **two-person RBAC separation** (`operator` requests → `admin` approves & executes).
- **Closed-Loop Post-Action Verification:** Incidents and security findings transition to `resolved` **only** after automated post-execution checks pass (live `/health` HTTP `200` polling or immediate verification re-scan). Failing actions retain the incident as `open` with full before/after diffs (`DiffViewerModal`).
- **PostgreSQL 16 + Zero-Config SQLite Failover:** Production containers run PostgreSQL 16 managed by Alembic (`backend/alembic/versions/001_initial_schema.py`), while local runs transparently fail over to SQLite (`PRAGMA foreign_keys=ON`) with zero-leak `managed_session()` connection tracking.
- **Immutable Compliance Audit Trail:** Records every login, telemetry collection, YAML policy scan, approval/rejection, and execution diff inside `audit_logs` (`/api/audit-logs`, `/api/audit-logs/summary`).

### Closed-Loop Remediation Lifecycle

```mermaid
flowchart LR
    A["1. Detection Engine<br/>(Prometheus Threshold / PyYAML SEC Rule)"] --> B["2. Deduplication & Triage<br/>(Fingerprint Incident / Finding Upsert)"]
    B --> C["3. Operator Proposal<br/>(Allowlisted ACTION_REGISTRY ID)"]
    C --> D["4. Admin RBAC Gate<br/>(Two-Person Approve & Execute)"]
    D --> E["5. Closed-Loop Verification<br/>(Live /health Poll / Repeat Scan)"]
    E -->|Verified| F["6. Resolved & Audited<br/>(Before/After Evidence + AuditLog)"]
    E -->|Failed| G["Failure Retained Open<br/>(Error Captured + AuditLog)"]
```

---

## System Architecture

```text
┌──────────────────────────────────┐       HTTP / JWT (Axios)       ┌──────────────────────────────────────────┐
│        React 18 Dashboard        │ <────────────────────────────> │         FastAPI Backend Gateway          │
│  Vite • Tailwind CSS • Recharts  │       (Nginx /api proxy)       │                Port 8000                 │
│  11 Views • Dark/Light • Port5173│                                │  • Auth & RBAC (JWT + bcrypt)            │
└──────────────────────────────────┘                                │  • PostgreSQL / SQLite Failover + Alembic│
                                                                    │  • Monitoring & Fingerprint Deduplication│
                                                                    │  • PyYAML Policy Engine (SEC-001..005)   │
                                                                    │  • Allowlisted Remediation Service       │
                                                                    └─────────────────────┬────────────────────┘
                                                                                          │
                         ┌────────────────────────────────────────────────────────────────┼────────────────────────────────────┐
                         ▼                                                                ▼                                    ▼
       ┌──────────────────────────────────┐                             ┌──────────────────────────────────┐ ┌──────────────────────────────────┐
       │     PostgreSQL 16 / SQLite       │                             │        Prometheus Server         │ │       Monitored Test-App         │
       │  7 Core Entities + FK Cascades   │                             │         v2.51.0 • :9090          │ │     FastAPI + prometheus-client  │
       │  Users, Resources, Metrics,      │                             │  • Scrapes /metrics every 5s     │ │            Port 8001             │
       │  Findings, Incidents, Jobs, Logs │                             │  • Evaluates 5 Alert Rules       │ │  • /health, /metrics, /simulate  │
       └──────────────────────────────────┘                             └──────────────────────────────────┘ └──────────────────────────────────┘
```

### Core Data Model (`backend/app/models/models.py`)

| Entity | Table | Purpose & Integrity Guarantees |
| :--- | :--- | :--- |
| `User` | `users` | Salted `bcrypt` password hashes and RBAC roles (`admin` vs `operator`). |
| `Resource` | `resources` | Registered cloud/application assets (`test-app-service`, `target-cloud-config`) with `ON DELETE CASCADE` children. |
| `Metric` | `metrics` | Composite-indexed time-series telemetry (`cpu_usage`, `memory_usage`, `latency_ms`, `app_health`), batch-seeded (120 rows). |
| `SecurityFinding` | `security_findings` | Static compliance findings (`SEC-001`–`SEC-005`) with target file, forensic evidence, recommendation, and `open`/`resolved` status. |
| `Incident` | `incidents` | Deduplicated runtime alerts keyed by `fingerprint` (`<Rule>:<resource_id>`) with `recommended_action`. |
| `RemediationJob` | `remediation_jobs` | Approval-gated execution records storing `action_type`, requester, approver, `before_evidence`, `after_evidence`, and `verification_passed`. |
| `AuditLog` | `audit_logs` | Immutable security audit log with actor metadata, action, target, result (`success`/`failure`/`rejected`), and timestamp. |

---

## Team Division & Module Ownership

| Member | Role | GitHub Author | Owned Modules & Key Deliverables |
| :--- | :--- | :--- | :--- |
| **Member 1** *(Team Lead)* | Backend & Database Architect | `antarikshchaurasia` | FastAPI API gateway, 7-entity ORM & FK cascades, JWT/bcrypt RBAC, Alembic migration (`001_initial_schema.py`), PG→SQLite dynamic failover, `db_metrics_service.py`, `seed.py` |
| **Member 2** | Frontend & UI/UX Engineer | `singhansh690-lang` | React 18 SPA, 11 full-featured views, Recharts analytics, `ThemeContext` (dark/light), `DiffViewerModal`, `SimulationPanel`, `ToastNotification`, `ErrorBoundary`, mobile responsive drawer |
| **Member 3** | Cloud Security & Policy Specialist | `Thunderemperor467` | `policies.yaml` (`SEC-001`–`SEC-005`), sample YAML manifests, crash-resilient PyYAML parser & edge-case guards, `scanner_service.py`, `compute_config_diff()`, `/scan` & `/reset-sample` routes |
| **Member 4** | Telemetry Monitoring & Simulation Lead | `sankalp-dixit` | Instrumented `test-app/app.py` (port `8001`), Prometheus `prometheus.yml` & `alert_rules.yml`, `monitoring_service.py` fingerprint deduplication engine, `run_evaluation.py` benchmark |
| **Member 5** | DevOps, Remediation & QA Lead | `Ashwanik27` | Allowlisted `remediation/actions.py` & `remediation_service.py`, 5-service `compose.yaml`, `Dockerfiles` + Nginx, GitHub Actions CI, `scripts/run_tests.py`, integration QA suites |

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, Tailwind CSS 3, React Router v6, Axios (JWT interceptors), Recharts 2, Lucide React |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic 1.13+, Uvicorn, HTTPX |
| **Auth & Security** | HS256 JWT (`python-jose[cryptography]`), `passlib[bcrypt]`, RBAC guards (`get_current_user`, `require_admin`) |
| **Database** | PostgreSQL 16 (`compose.yaml`) + zero-config SQLite failover (`sqlite:///./cloudshield.db`, `PRAGMA foreign_keys=ON`) |
| **Monitoring & Alerting** | Prometheus (`prom/prometheus:v2.51.0`), `prometheus-client`, 5 threshold alert rules (`monitoring/alert_rules.yml`) |
| **Policy & Remediation** | `PyYAML`, OWASP/CIS scanner (`scanner_service.py`), unified diff engine, hardcoded `ACTION_REGISTRY` allowlist |
| **DevOps & Quality** | Docker Compose, multi-stage Nginx SPA container, Pytest (`47` tests), GitHub Actions 3-job CI, Vercel config |

---

## Quickstart

### Prerequisites

- **Option A (Docker):** Docker Engine & Docker Compose v2
- **Option B (Local-First):** Python 3.11+ and Node.js 20+

---

### Option A: One-Command Docker Compose Stack (Recommended)

Boot all 5 containerized services (`postgres`, `prometheus`, `test-app`, `backend`, `frontend`) with a single command:

```bash
docker compose up --build
```

| Service | URL | Notes |
| :--- | :--- | :--- |
| **React Dashboard** | [http://localhost:5173](http://localhost:5173) | Served via Nginx; proxies `/api/*` to backend |
| **FastAPI Swagger UI** | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive OpenAPI schema (`/redoc` also enabled) |
| **Prometheus Console** | [http://localhost:9090](http://localhost:9090) | Scrapes `test-app` & `backend` every `5s` |
| **Monitored Test-App** | [http://localhost:8001](http://localhost:8001) | Exposes `/health`, `/metrics`, `/simulate/*`, `/fail/*` |
| **PostgreSQL 16** | `localhost:5432` | DB: `cloudshield` • User: `cloudshield` |

---

### Option B: Local-First Development (Without Docker)

When PostgreSQL is unreachable or unconfigured, CloudShield automatically fails over to local SQLite (`cloudshield.db`) via `initialize_engine_with_fallback()`.

#### 1. Configure Environment (Optional)

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```

> Defaults work out of the box locally (`DATABASE_URL=sqlite:///./cloudshield.db`, `TEST_APP_URL=http://localhost:8001`, `VITE_API_BASE_URL=http://localhost:8000`).

#### 2. Install Dependencies & Initialize Database

```bash
pip install -r backend/requirements.txt
alembic upgrade head        # Optional when using PostgreSQL/SQLite migrations
python backend/app/seed.py  # Also runs automatically on FastAPI startup
cd frontend && npm install && cd ..
```

#### 3. Launch Services in 3 Terminals

```bash
# Terminal 1 — Instrumented Monitored Microservice (:8001)
python test-app/app.py

# Terminal 2 — FastAPI Backend Gateway (:8000)
python -m uvicorn backend.app.main:app --port 8000 --reload

# Terminal 3 — React 18 Vite Frontend (:5173)
cd frontend && npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## Pre-Seeded Accounts & RBAC

On first startup, CloudShield seeds two role-separated accounts (with **1-Click Demo Login** buttons on the Login page):

| Role | Email | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Administrator** (`admin`) | `admin@cloudshield.local` | `Admin@123` | Full privileges: view telemetry & posture, manage resources, trigger scans & fault simulations, acknowledge & resolve incidents, submit requests, **approve/reject & execute remediation jobs**, audit compliance logs. |
| **Operator** (`operator`) | `operator@cloudshield.local` | `Operator@123` | Read telemetry, resources, findings, and incidents; trigger scans/simulations; acknowledge incidents; **submit remediation requests**. Strictly blocked (`403 Forbidden`) from approving or executing remediations. |

---

## Security Policies & Allowlisted Remediation

### 1. OWASP/CIS Policy Rules (`security-rules/policies.yaml`)

| Rule ID | Policy Name | Severity | Target Manifest Path | Allowlisted Fix |
| :--- | :--- | :---: | :--- | :--- |
| `SEC-001` | Public Storage Access Enabled | `high` | `storage.public_access` | `FIX_SEC_001` |
| `SEC-002` | Missing Storage Encryption Requirement | `medium` | `storage.encryption_required` / `algorithm` | `FIX_SEC_002` |
| `SEC-003` | Wildcard IAM Administrative Permissions | `critical` | `iam.actions` / `iam.resources` | `FIX_SEC_003` |
| `SEC-004` | Unrestricted Inbound Access on Sensitive Ports (`22`, `3389`, `5432`) | `high` | `network.ingress_rules` (`0.0.0.0/0`) | `FIX_SEC_004` |
| `SEC-005` | Privileged Execution Enabled in Container Spec | `high` | `container.privileged` | `FIX_SEC_005` |

### 2. Prometheus Alert Rules (`monitoring/alert_rules.yml`)

| Alert Name | PromQL Expression | Evaluation Window | Severity | Recommended Action |
| :--- | :--- | :---: | :---: | :--- |
| `ApplicationUnavailable` | `app_health_status == 0` | `5s` | `critical` | `RESTART_TEST_APP` |
| `HighCPUUtilization` | `app_cpu_usage_percent > 80` | `10s` | `high` | `RESTART_TEST_APP` |
| `HighMemoryUtilization` | `app_memory_usage_percent > 85` | `10s` | `high` | `RESTART_TEST_APP` |
| `HighErrorRate` | `rate(http_errors_total[1m]) > 1` | `10s` | `high` | `RESTART_TEST_APP` |
| `HighRequestLatency` | `app_request_latency_ms > 1000` | `10s` | `medium` | `RESTART_TEST_APP` |

### 3. Allowlisted Action Registry (`remediation/actions.py`)

Arbitrary command strings or unknown action identifiers are rejected (`400 Bad Request`). Only keys in `ACTION_REGISTRY` execute:
- `RESTART_TEST_APP` — Invokes `/simulate/recover` on `test-app` and polls `/health` for up to `5s` until HTTP `200 OK` is verified.
- `FIX_SEC_001` through `FIX_SEC_005` — Atomically patches `security-rules/samples/target_infrastructure.yaml`, followed by an automated repeat `run_security_scan()` verification.
- `SIMULATE_FAILED_ACTION` — Deterministic failing verification hook validating that unverified remediations leave the incident `open`.

---

## Live Demonstration Scenarios

### Scenario A: Runtime Health Outage & Verified Closed-Loop Recovery

1. Sign in at [http://localhost:5173](http://localhost:5173) as `operator@cloudshield.local`.
2. On **Dashboard** (`SimulationPanel`), trigger **Simulate Outage (HTTP 500)**.
3. Live telemetry records `app_health = 0.0`, and fingerprint deduplication opens a single critical incident (`ApplicationUnavailable:1`) in **Incidents** even across repeated scrapes.
4. Click **Request Recovery** (`RESTART_TEST_APP`) to enqueue a `pending` remediation job.
5. Sign in as **Administrator** (`admin@cloudshield.local`), open **Remediation**, inspect context, and click **Approve & Execute**.
6. The worker recovers `test-app`, verifies HTTP `200 OK` on `/health`, marks the incident `resolved`, and records the full trail in **Audit Logs**.

### Scenario B: IaC Misconfiguration Assessment, Diff Inspection & Auto-Patching

1. Navigate to **Security Findings** (`/findings`) or **Security Posture** (`/security`) and click **Reset Vulnerable Config** → **Run Security Scan**.
2. Five active violations (`SEC-001`–`SEC-005`) appear from `target_infrastructure.yaml` with rule evidence and hardened reference diffs (`/api/findings/diff`).
3. Request an auto-fix (`FIX_SEC_001`) as `operator`, then approve & execute it as `admin` (reviewing before/after diffs in `DiffViewerModal`).
4. The worker sets `storage.public_access: false`, runs an automatic verification scan, and transitions `SEC-001` to `resolved`.

---

## API Overview

All protected endpoints require `Authorization: Bearer <JWT>`. Explore interactive schemas at [http://localhost:8000/docs](http://localhost:8000/docs).

| Router Prefix | Key Endpoints | Auth / Role |
| :--- | :--- | :--- |
| System Probes | `GET /api/health`, `GET /api/health/db`, `GET /api/version` | Public |
| `/api/auth` | `POST /login`, `POST /register`, `GET /me` | Public (`login`/`register`), Authenticated (`me`) |
| `/api/resources` | `GET /`, `GET /{resource_id}`, `POST /`, `DELETE /{resource_id}`, `POST /metrics`, `GET /{resource_id}/metrics` | Authenticated (`POST`/`DELETE` **Admin only**) |
| `/api/monitoring` | `GET /summary`, `POST /collect`, `POST /simulate`, `POST /webhook` | Authenticated (`webhook` open for Prometheus) |
| `/api/incidents` | `GET /`, `GET /{incident_id}`, `POST /`, `POST /{incident_id}/acknowledge`, `POST /{incident_id}/resolve`, `POST /{incident_id}/remediation-requests` | Authenticated (`resolve` **Admin only**) |
| `/api/findings` | `GET /`, `GET /policies`, `GET /diff`, `GET /{finding_id}`, `POST /scan`, `POST /reset-sample`, `POST /`, `PATCH /{finding_id}/status`, `POST /{finding_id}/remediation-requests` | Authenticated (`POST /`, `PATCH` **Admin only**) |
| `/api/remediation` | `GET /`, `GET /{job_id}`, `POST /{job_id}/approve`, `POST /{job_id}/execute`, `DELETE /{job_id}` | Authenticated (`approve`, `execute`, `delete` **Admin only**) |
| `/api/audit-logs` | `GET /`, `GET /summary`, `GET /{log_id}` | Authenticated |

---

## Testing, CI & Empirical Evaluation

### 1. Automated Pytest Suite (`47` Tests Passed)

```bash
python scripts/run_tests.py
# Or directly:
python -m pytest backend/tests -v
```

| Test Module | Count | Coverage Highlights |
| :--- | :---: | :--- |
| `test_api_rbac.py` | `6` | Password hashing, JWT signing/decoding, unauthenticated `401` guards, registration & operator `403` boundaries |
| `test_week3_routes.py` | `3` | Incident acknowledge/resolve, finding remediation queue & duplicate rejection, `transactional()` rollback verification |
| `test_week4_db_optimization.py` | `6` | PG→SQLite dynamic failover, zero-leak `managed_session`, `ON DELETE CASCADE`, `GROUP BY` metrics, `/api/health/db`, idempotent seed, Alembic check |
| `test_monitoring_dedup.py` | `9` | `test-app` health & fault endpoints, Prom text parsing, fingerprint deduplication, Alertmanager webhook handling, YAML rule validation |
| `test_unit_scanner.py` | `12` | `SEC-001`–`SEC-005` positive/negative cases, missing/malformed YAML & non-dict/null edge cases, reference diffing, DB upsert/resolve, end-to-end post-patch scan |
| `test_integration_workflows.py` | `4` | Closed-loop Scenario A restart, Scenario B config fix, failure retention (incident stays `open`), operator execute `403` rejection |
| `test_devops_and_remediation.py` | `7` | `CONTRIBUTING.md`/`pytest.ini`, Dockerfiles & Nginx config, 5-service `compose.yaml`, `ACTION_REGISTRY` allowlist & rejection, 3-job CI YAML |

### 2. Telemetry & Deduplication Evaluation Benchmark (`scripts/run_evaluation.py`)

```bash
python scripts/run_evaluation.py
```

Executes 6 experiments (`EXP-01` through `EXP-06`) and writes measured results to [`docs/evaluation-results.md`](docs/evaluation-results.md):
- **Detection Rate:** `100.0%` across application outages (`EXP-01`), sustained CPU (`EXP-02`), and concurrent memory/latency (`EXP-03`)
- **Alert Storm Suppression:** `96.0%` (`EXP-04`: `25` consecutive CPU spikes collapsed into `1` open incident)
- **Webhook & Prom Parser Accuracy:** `100.0%` (`EXP-05` & `EXP-06`)

### 3. Frontend Production Build & GitHub Actions CI (`.github/workflows/ci.yml`)

```bash
cd frontend && npm run build   # Production Vite bundle verification
```

GitHub Actions executes 3 parallel CI jobs on pushes/PRs to `main` and `develop`:
1. **`backend-test-and-eval`** — Python 3.12 + `pytest backend/tests -v` + `python scripts/run_evaluation.py`
2. **`frontend-build`** — Node 20 + `npm run build`
3. **`compose-validation`** — `docker compose config` verification

---

## Repository Structure

```text
CloudShield/
├── .github/
│   ├── pull_request_template.md     # Standardized PR review & testing checklist
│   └── workflows/ci.yml             # 3-job GitHub Actions CI pipeline
├── backend/
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/001_initial_schema.py
│   ├── app/
│   │   ├── api/                     # FastAPI routers (auth, resources, monitoring, incidents, findings, remediation, audit)
│   │   ├── core/                    # Settings config, PG/SQLite failover engine, JWT & RBAC helpers
│   │   ├── models/                  # 7-entity SQLAlchemy 2.0 ORM with FK cascades & composite indexes
│   │   ├── schemas/                 # Pydantic v2 validation & response models
│   │   ├── services/                # monitoring, scanner, remediation, audit, db_metrics aggregation
│   │   ├── main.py                  # FastAPI entrypoint, health probes & lifespan seeder
│   │   └── seed.py                  # Idempotent demo data, 120-row telemetry & baseline security scan
│   ├── tests/                       # 47 Pytest unit, DB, monitoring, scanner, RBAC & integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/              # Navbar, Sidebar, SimulationPanel, StatusBadge, DiffViewerModal, ToastNotification, ErrorBoundary, KpiCard, ProtectedRoute
│   │   ├── context/                 # AuthContext (JWT) & ThemeContext (Dark/Light mode)
│   │   ├── pages/                   # Dashboard, Resources, Monitoring, SecurityFindings, SecurityPosture, Incidents, Remediation, AuditLogs, Reports, Settings, Login
│   │   └── services/                # Axios API clients & response interceptors
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── vercel.json
│   └── package.json
├── monitoring/
│   ├── prometheus.yml               # 5s scrape target configuration for test-app & backend
│   └── alert_rules.yml              # 5 Prometheus alerting rules
├── remediation/
│   ├── __init__.py
│   └── actions.py                   # Hardcoded ACTION_REGISTRY allowlist handlers
├── security-rules/
│   ├── README.md                    # Policy & sample manifest guide
│   ├── policies.yaml                # SEC-001 through SEC-005 declarative benchmarks
│   └── samples/
│       ├── target_infrastructure.yaml
│       ├── unsafe_backup.yaml
│       └── safe_reference.yaml
├── test-app/
│   ├── app.py                       # Instrumented microservice (:8001: /health, /metrics, /simulate/*, /fail/*)
│   ├── Dockerfile
│   └── requirements.txt
├── scripts/
│   ├── run_tests.py                 # Automated isolated Pytest runner
│   └── run_evaluation.py            # Telemetry MTTD & deduplication benchmark harness
├── docs/                            # Capstone engineering & architecture documentation
├── alembic.ini                      # Alembic migration configuration
├── compose.yaml                     # 5-service Docker Compose orchestration
├── CONTRIBUTING.md                  # Branching, style & PR contribution guidelines
├── pytest.ini                       # Pytest & asyncio loop scope config
└── .env.example                     # Root environment variable template
```

---

## Documentation Index

- [1-Month 5-Member Execution Plan](docs/1-MONTH-5-MEMBER-PROJECT-PLAN.md)
- [Problem Statement & Scope](docs/problem-statement.md)
- [Requirements & Acceptance Criteria](docs/requirements.md)
- [System Architecture & Use Cases](docs/use-cases.md)
- [Database & Failover Architecture (Member 1)](docs/database-architecture.md)
- [Security Policy & Edge-Case Architecture (Member 3)](docs/security-policy-architecture.md)
- [Telemetry Monitoring & Deduplication Architecture (Member 4)](docs/monitoring-architecture.md)
- [Empirical Benchmark Results (Member 4)](docs/evaluation-results.md)
- [DevOps, Allowlisted Remediation & CI Guide (Member 5)](docs/devops-and-remediation.md)
- [Contribution Guidelines](CONTRIBUTING.md)
