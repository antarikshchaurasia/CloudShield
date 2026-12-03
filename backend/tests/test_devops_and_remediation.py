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
