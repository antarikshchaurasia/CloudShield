from unittest.mock import patch
from backend.app.models.models import Incident, SecurityFinding


def test_scenario_a_app_recovery_workflow(client, admin_headers, operator_headers, db_session):
    incident = Incident(
        fingerprint="ApplicationUnavailable:1",
        resource_id=1,
        title="Critical: Application Health Probe Outage",
        severity="critical",
        status="open",
        evidence="Health returned 500",
        recommended_action="RESTART_TEST_APP",
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)

    res_req = client.post(
        f"/api/incidents/{incident.id}/remediation-requests",
        json={"action_type": "RESTART_TEST_APP", "notes": "Health probe failing"},
        headers=operator_headers,
    )
    assert res_req.status_code == 200
    job_id = res_req.json()["id"]
    assert res_req.json()["status"] == "pending"

    res_dup = client.post(
        f"/api/incidents/{incident.id}/remediation-requests",
        json={"action_type": "RESTART_TEST_APP"},
        headers=operator_headers,
    )
    assert res_dup.status_code == 400

    mock_result = {
        "success": True,
        "verification_passed": True,
        "before_evidence": "HTTP 500: Outage",
        "after_evidence": "HTTP 200 OK: Healthy",
        "error": None,
    }
    with patch.dict("remediation.actions.ACTION_REGISTRY", {"RESTART_TEST_APP": lambda **kw: mock_result}):
        res_exec = client.post(f"/api/remediation/{job_id}/execute", headers=admin_headers)
        assert res_exec.status_code == 200
        data = res_exec.json()
        assert data["status"] == "succeeded"
        assert data["verification_passed"] is True

    db_session.refresh(incident)
    assert incident.status == "resolved"
    assert incident.resolved_at is not None


def test_scenario_b_config_remediation_workflow(client, admin_headers, operator_headers, db_session):
    finding = SecurityFinding(
        rule_id="SEC-001",
        rule_name="Public Storage Access Enabled",
        severity="high",
        target_file="test_target.yaml",
        evidence="storage.public_access = true",
        recommendation="Disable public access",
        status="open",
    )
    db_session.add(finding)
    db_session.commit()
    db_session.refresh(finding)

    res_req = client.post(
        f"/api/findings/{finding.id}/remediation-requests",
        json={"action_type": "FIX_SEC_001"},
        headers=operator_headers,
    )
    assert res_req.status_code == 200
    job_id = res_req.json()["id"]

    mock_result = {
        "success": True,
        "verification_passed": True,
        "before_evidence": "storage.public_access was true",
        "after_evidence": "Patched storage.public_access = false",
        "error": None,
    }
    with patch.dict("remediation.actions.ACTION_REGISTRY", {"FIX_SEC_001": lambda **kw: mock_result}):
        with patch("backend.app.services.remediation_service.run_security_scan"):
            res_exec = client.post(f"/api/remediation/{job_id}/execute", headers=admin_headers)
            assert res_exec.status_code == 200
            assert res_exec.json()["status"] == "succeeded"

    db_session.refresh(finding)
    assert finding.status == "resolved"


def test_failure_retention_when_action_fails(client, admin_headers, operator_headers, db_session):
    """If remediation fails verification, Incident must remain OPEN."""
    incident = Incident(
        fingerprint="UnstableApp:1",
        resource_id=1,
        title="Unstable App Failure",
        severity="high",
        status="open",
        evidence="Outage",
        recommended_action="SIMULATE_FAILED_ACTION",
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)

    res_req = client.post(
        f"/api/incidents/{incident.id}/remediation-requests",
        json={"action_type": "SIMULATE_FAILED_ACTION"},
        headers=operator_headers,
    )
    job_id = res_req.json()["id"]

    res_exec = client.post(f"/api/remediation/{job_id}/execute", headers=admin_headers)
    assert res_exec.status_code == 200
    job_data = res_exec.json()
    assert job_data["status"] == "failed"
    assert job_data["verification_passed"] is False

    db_session.refresh(incident)
    assert incident.status == "open"


def test_operator_cannot_execute_remediation_job(client, operator_headers, db_session):
    incident = Incident(
        fingerprint="RbacExecGuard:1",
        resource_id=1,
        title="RBAC execution boundary check",
        severity="high",
        status="open",
    )
    db_session.add(incident)
    db_session.commit()
    db_session.refresh(incident)

    job_id = client.post(
        f"/api/incidents/{incident.id}/remediation-requests",
        json={"action_type": "RESTART_TEST_APP"},
        headers=operator_headers,
    ).json()["id"]

    res = client.post(f"/api/remediation/{job_id}/execute", headers=operator_headers)
    assert res.status_code == 403
