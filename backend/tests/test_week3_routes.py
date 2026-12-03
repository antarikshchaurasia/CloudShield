import pytest
from backend.app.models.models import Incident, SecurityFinding, RemediationJob, AuditLog, Resource
from backend.app.core.database import transactional


def test_incident_crud_acknowledge_and_resolve(client, admin_headers, operator_headers, db_session):
    res_create = client.post(
        "/api/incidents",
        json={
            "fingerprint": "HighCpuUsage:1",
            "resource_id": 1,
            "title": "CPU threshold exceeded",
            "severity": "critical",
            "evidence": "cpu_usage=96.5%",
            "recommended_action": "RESTART_TEST_APP",
        },
        headers=operator_headers,
    )
    assert res_create.status_code == 200
    inc_id = res_create.json()["id"]
    assert res_create.json()["status"] == "open"

    # Acknowledge by operator
    res_ack = client.post(
        f"/api/incidents/{inc_id}/acknowledge",
        json={"notes": "Investigating load spike"},
        headers=operator_headers,
    )
    assert res_ack.status_code == 200
    assert res_ack.json()["status"] == "acknowledged"

    # Resolve requires admin
    assert client.post(f"/api/incidents/{inc_id}/resolve", headers=operator_headers).status_code == 403
    res_resolved = client.post(f"/api/incidents/{inc_id}/resolve", headers=admin_headers)
    assert res_resolved.status_code == 200
    assert res_resolved.json()["status"] == "resolved"
    assert res_resolved.json()["resolved_at"] is not None


def test_findings_crud_and_remediation_approval_queue(client, admin_headers, operator_headers):
    res_find = client.post(
        "/api/findings",
        json={
            "rule_id": "SEC-001",
            "rule_name": "Public Storage Access",
            "severity": "high",
            "resource_id": 2,
            "target_file": "target_infrastructure.yaml",
            "evidence": "public_access: true",
            "recommendation": "Set public_access: false",
        },
        headers=admin_headers,
    )
    assert res_find.status_code == 200
    finding_id = res_find.json()["id"]

    # Operator requests remediation job
    res_job = client.post(
        f"/api/findings/{finding_id}/remediation-requests",
        json={"action_type": "FIX_SEC_001", "notes": "Patch public bucket"},
        headers=operator_headers,
    )
    assert res_job.status_code == 200
    job_id = res_job.json()["id"]
    assert res_job.json()["status"] == "pending"

    # Duplicate pending job rejected
    res_dup = client.post(
        f"/api/findings/{finding_id}/remediation-requests",
        json={"action_type": "FIX_SEC_001"},
        headers=operator_headers,
    )
    assert res_dup.status_code == 400

    # Operator cannot approve; admin can approve
    assert client.post(f"/api/remediation/{job_id}/approve", json={"approved": True}, headers=operator_headers).status_code == 403
    res_app = client.post(
        f"/api/remediation/{job_id}/approve",
        json={"approved": True, "comment": "Approved by lead"},
        headers=admin_headers,
    )
    assert res_app.status_code == 200
    assert res_app.json()["status"] == "approved"


def test_audit_trail_and_transactional_rollback(client, admin_headers, db_session):
    res_audit = client.get("/api/audit-logs", headers=admin_headers)
    assert res_audit.status_code == 200
    assert isinstance(res_audit.json(), list)

    res_summary = client.get("/api/audit-logs/summary", headers=admin_headers)
    assert res_summary.status_code == 200
    assert "total_events" in res_summary.json()

    # Transaction rollback test: invalid operation inside transactional block rolls back cleanly
    before_count = db_session.query(Incident).count()
    with pytest.raises(RuntimeError):
        with transactional(db_session):
            db_session.add(
                Incident(
                    fingerprint="RollbackTest:1",
                    resource_id=1,
                    title="Should roll back",
                    severity="low",
                    status="open",
                )
            )
            raise RuntimeError("Simulated mid-transaction failure")

    assert db_session.query(Incident).count() == before_count
