import importlib.util
from pathlib import Path
import yaml
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_test_app():
    app_file = REPO_ROOT / "test-app" / "app.py"
    spec = importlib.util.spec_from_file_location("cloudshield_test_app", app_file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_test_app_baseline_health_and_metrics():
    mod = _load_test_app()
    client = TestClient(mod.app)

    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["service"] == "CloudShield-Monitored-Test-App"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"

    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    assert "app_health_status" in metrics_res.text
    assert "app_cpu_usage_percent" in metrics_res.text
