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
