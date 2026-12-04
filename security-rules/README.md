# CloudShield Security Policy Ruleset

Declarative YAML policy benchmarks aligned with **OWASP Top 10 for Cloud** and **CIS Cloud Foundations**.

## Rule Catalog

| Rule ID | Name | Severity | Target Section | Remediation Action |
|---|---|---|---|---|
| `SEC-001` | Public Storage Access Enabled | High | `storage` | `FIX_SEC_001` |
| `SEC-002` | Missing Storage Encryption Requirement | Medium | `storage` | `FIX_SEC_002` |
| `SEC-003` | Wildcard IAM Administrative Permissions | Critical | `iam` | `FIX_SEC_003` |
| `SEC-004` | Unrestricted Inbound Access on Sensitive Ports | High | `network` | `FIX_SEC_004` |
| `SEC-005` | Privileged Execution Enabled in Container Spec | High | `container` | `FIX_SEC_005` |
