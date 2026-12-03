from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_contributing_and_pytest_ini_exist():
    assert (REPO_ROOT / "CONTRIBUTING.md").is_file()
    assert (REPO_ROOT / "pytest.ini").is_file()
    assert (REPO_ROOT / ".github" / "pull_request_template.md").is_file()


def test_dockerfiles_and_nginx_config_present():
    assert (REPO_ROOT / "backend" / "Dockerfile").is_file()
    assert (REPO_ROOT / "test-app" / "Dockerfile").is_file()
    assert (REPO_ROOT / "frontend" / "Dockerfile").is_file()
    assert (REPO_ROOT / "frontend" / "nginx.conf").is_file()


def test_compose_yaml_defines_five_services_and_healthchecks():
    compose = yaml.safe_load((REPO_ROOT / "compose.yaml").read_text(encoding="utf-8"))
    services = set(compose["services"].keys())
    assert services == {"postgres", "prometheus", "test-app", "backend", "frontend"}
    assert "healthcheck" in compose["services"]["postgres"]
    assert "healthcheck" in compose["services"]["test-app"]


def test_automated_pytest_runner_script_present():
    assert (REPO_ROOT / "scripts" / "run_tests.py").is_file()


def test_allowlisted_yaml_patch_actions(tmp_path):
    from remediation.actions import (
        ACTION_REGISTRY,
        action_fix_sec_001,
        action_fix_sec_002,
        action_fix_sec_003,
        action_fix_sec_004,
        action_fix_sec_005,
        action_simulate_failed_action,
    )

    assert set(ACTION_REGISTRY.keys()) == {
        "RESTART_TEST_APP",
        "FIX_SEC_001",
        "FIX_SEC_002",
        "FIX_SEC_003",
        "FIX_SEC_004",
        "FIX_SEC_005",
        "SIMULATE_FAILED_ACTION",
    }

    sample_yaml = tmp_path / "infra.yaml"
    sample_yaml.write_text(
        "storage:\n  public_access: true\n"
        "iam:\n  actions: ['*']\n"
        "network:\n  ingress_rules:\n    - port: 22\n      cidr: 0.0.0.0/0\n"
        "container:\n  privileged: true\n",
        encoding="utf-8",
    )

    assert action_fix_sec_001(target_path=str(sample_yaml))["verification_passed"] is True
    assert action_fix_sec_002(target_path=str(sample_yaml))["verification_passed"] is True
    assert action_fix_sec_003(target_path=str(sample_yaml))["verification_passed"] is True
    assert action_fix_sec_004(target_path=str(sample_yaml))["verification_passed"] is True
    assert action_fix_sec_005(target_path=str(sample_yaml))["verification_passed"] is True

    updated = yaml.safe_load(sample_yaml.read_text(encoding="utf-8"))
    assert updated["storage"]["public_access"] is False
    assert updated["storage"]["algorithm"] == "AES-256"
    assert updated["network"]["ingress_rules"][0]["cidr"] == "10.0.0.0/8"
    assert updated["container"]["privileged"] is False
    assert action_simulate_failed_action()["verification_passed"] is False


def test_unallowlisted_remediation_action_rejected(client, operator_headers, db_session):
    from backend.app.models.models import Incident

    inc = Incident(
        fingerprint="ArbitraryCmdTest:1",
        resource_id=1,
        title="Command injection attempt guard",
        severity="high",
        status="open",
    )
    db_session.add(inc)
    db_session.commit()
    db_session.refresh(inc)

    res = client.post(
        f"/api/incidents/{inc.id}/remediation-requests",
        json={"action_type": "RM_RF_ROOT_SHELL"},
        headers=operator_headers,
    )
    assert res.status_code == 400
    assert "not permitted" in res.json()["detail"]


def test_github_actions_ci_workflow_valid():
    ci_cfg = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    assert {"backend-test-and-eval", "frontend-build", "compose-validation"} == set(ci_cfg["jobs"].keys())
