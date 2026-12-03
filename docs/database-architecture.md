# CloudShield Backend & Database Architecture (Member 1)

## 1. Entity Relationship & Cascade Design
All seven relational entities inherit from `backend.app.core.database.Base`:

- `users` -> tracks RBAC accounts (`admin`, `operator`).
- `resources` -> monitored targets (`application`, `storage_config`). Deleting a resource triggers `ON DELETE CASCADE` on `metrics`, `security_findings`, and `incidents`.
- `metrics` -> indexed by `(resource_id, timestamp)` (`idx_metric_resource_timestamp`) for fast telemetry window queries.
- `security_findings` -> indexed by `(rule_id, status)` (`idx_finding_rule_status`).
- `incidents` -> indexed by `(fingerprint, status)` (`idx_incident_fingerprint_status`).
- `remediation_jobs` -> references `incidents`/`security_findings` with `ON DELETE CASCADE`, and `users.approved_by` with `ON DELETE SET NULL`.
- `audit_logs` -> compliance trail retaining actor email with `ON DELETE SET NULL` on `actor_id`.
