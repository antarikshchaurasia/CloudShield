# Contributing to CloudShield

## Branching & Protection Workflow
- **`main`**: Production-ready branch; direct force-pushes are prohibited.
- **`develop`**: Integration branch for sprint milestones (Weeks 1-4).
- **Feature branches**: Create scoped branches (`feat/<module>`, `fix/<issue>`, `ci/<pipeline>`).
- **Required Checks before Merge**:
  1. All Pytest test cases passing (`pytest backend/tests -v`)
  2. Empirical evaluation report generation cleanly passing (`python scripts/run_evaluation.py`)
  3. Valid `compose.yaml` syntax (`docker compose config`)
