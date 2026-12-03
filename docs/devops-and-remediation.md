# CloudShield DevOps, Orchestration & Safe Auto-Remediation (Member 5)

## 1. Zero Arbitrary Execution Security Model
To prevent arbitrary code execution or command injection, CloudShield strictly forbids raw shell execution from API parameters or UI inputs:
- Operators submit a remediation request specifying an `action_type` string.
- Requests are validated against `remediation.actions.ACTION_REGISTRY` (`400 Bad Request` otherwise).
- Admins must approve and trigger `/api/remediation/{job_id}/execute`.
- Only when closed-loop post-action verification returns `verification_passed = True` does an incident resolve; failures retain `open` status.


## 2. Week 1 Multi-Container Blueprint
Services communicate over Compose's internal DNS (`postgres:5432`, `prometheus:9090`, `test-app:8001`, `backend:8000`, `frontend:5173`).


## 3. Containerization & Test Automation (Week 2)
- Multi-service orchestration in `compose.yaml` (`postgres`, `prometheus`, `test-app`, `backend`, `frontend`).
- Isolated Pytest runner: `python scripts/run_tests.py` (enforces SQLite in-memory/local fallback).


## 4. Allowlisted Remediation Registry & Verification (Week 3)
`remediation/actions.py` exposes `ACTION_REGISTRY`:
- `RESTART_TEST_APP` (Scenario A: health polling for up to 5s)
- `FIX_SEC_001` .. `FIX_SEC_005` (Scenario B: safe YAML key patching)
- `SIMULATE_FAILED_ACTION` (Verification failure retention gate)


## 5. CI/CD & Single-Command Docker Compose Boot (Week 4)
- GitHub Actions pipeline (`.github/workflows/ci.yml`): validates Pytest suite, evaluation benchmark, frontend Vite production bundle, and `docker compose config`.
- Single-command stack boot:
```bash
docker compose up --build -d
python scripts/run_tests.py
```
