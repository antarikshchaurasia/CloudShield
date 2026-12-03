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
