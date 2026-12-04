# CloudShield Security Policy & Compliance Engine (Member 3)

**Owner:** Member 3 — Cloud Security & Policy Specialist  
**Core Technologies:** PyYAML, Python Static Configuration Analysis, OWASP Cloud Top 10, CIS Benchmarks

## 1. Threat Model & Compliance Alignment (Week 1)

| Rule ID | Threat Vector | OWASP / CIS Mapping | Target YAML Key |
|---|---|---|---|
| `SEC-001` | Accidental public bucket/blob exposure | OWASP Cloud A01 / CIS Storage 1.2 | `storage.public_access` |
| `SEC-002` | Unencrypted data at rest | OWASP Cryptographic Failures / CIS Storage 2.1 | `storage.encryption_required`, `storage.algorithm` |
| `SEC-003` | Over-privileged wildcard IAM actions/resources | OWASP Broken Access Control / CIS IAM 1.16 | `iam.actions`, `iam.resources` |
| `SEC-004` | Public internet exposure of SSH/RDP/Postgres (`0.0.0.0/0`) | OWASP Security Misconfiguration / CIS Networking 5.2 | `network.ingress_rules` |
| `SEC-005` | Root-equivalent privileged container execution | CIS Docker/Container Benchmark 5.4 | `container.privileged` |

### Allowlisted Auto-Remediation Mapping

Every rule defined in `security-rules/policies.yaml` maps strictly 1-to-1 with an allowlisted patch handler in Member 5's `ACTION_REGISTRY`:
- `SEC-001` -> `FIX_SEC_001`
- `SEC-002` -> `FIX_SEC_002`
- `SEC-003` -> `FIX_SEC_003`
- `SEC-004` -> `FIX_SEC_004`
- `SEC-005` -> `FIX_SEC_005`

## 2. PyYAML Parser Engine & Initial Controls (Week 2)

- `load_yaml(file_path)` encapsulates `yaml.safe_load` inside explicit `(success, data, error)` tuples so malformed files never leak uncaught tracebacks.
- `load_policies()` reads rule metadata (`severity`, `remediation_action`, `recommendation`) directly from `security-rules/policies.yaml`.
- Initial controls implemented: `SEC-001` (public storage exposure) and `SEC-002` (missing/weak `AES-256` storage encryption).

## 3. Complete Ruleset, Closed-Loop Scan Sync & Diffing (Week 3)

- Added `SEC-003` (IAM wildcard `*` or `service:*`), `SEC-004` (`0.0.0.0/0` exposure on ports `22/3389/5432`), and `SEC-005` (`container.privileged: true`).
- `run_security_scan()` links findings to `target-cloud-config`, upserts recurring violations without duplicates, automatically flips findings to `resolved` once patched, and logs `SECURITY_SCAN_COMPLETED`.
- `compute_config_diff()` produces a unified diff comparing active YAML manifests against `security-rules/samples/safe_reference.yaml`, exposed on `GET /api/findings/diff`.

## 4. Edge-Case Hardening & Verification Matrix (Week 4)

| Edge Case | Handled In | Safeguard Behavior |
|---|---|---|
| Missing YAML manifest path | `load_yaml()` | Returns `(False, None, "File not found: ...")` and logs `SECURITY_SCAN_FAILED` |
| Syntax error / unclosed bracket | `load_yaml()` | Catches PyYAML parser exceptions without 500 Internal Server Error |
| Non-dict YAML root (e.g. list/scalar) | `load_yaml()` | Rejects invalid top-level type gracefully with structured error message |
| Null subsections (`storage: null`) | `evaluate_rules()` | Normalizes to `{}` prior to rule evaluation |
| Non-list IAM fields or string ports | `evaluate_rules()` | Coerces/guards types safely in `SEC-003` and `SEC-004` |
| Re-violated previously resolved rule | `run_security_scan()` | Reopens finding (`status="open"`), refreshes evidence, increments `new_findings` |
