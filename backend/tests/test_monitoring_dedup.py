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


def test_test_app_fault_injection_and_recovery():
    mod = _load_test_app()
    client = TestClient(mod.app)

    r_cpu = client.post("/fail/cpu")
    assert r_cpu.status_code == 200
    assert r_cpu.json()["current_mode"] == "high_cpu"
    assert "app_cpu_usage_percent" in client.get("/metrics").text

    r_mem = client.post("/fail/memory")
    assert r_mem.status_code == 200
    assert r_mem.json()["current_mode"] == "high_memory"

    r_rec = client.post("/simulate/recover")
    assert r_rec.status_code == 200
    assert r_rec.json()["current_mode"] == "healthy"


def test_test_app_unhealthy_outage_mode():
    mod = _load_test_app()
    client = TestClient(mod.app)

    res = client.post("/simulate/failure", json={"mode": "unhealthy"})
    assert res.status_code == 200
    assert client.get("/health").status_code == 500

    metrics_text = client.get("/metrics").text
    assert "app_health_status 0.0" in metrics_text

    # Reset back to healthy
    client.post("/simulate/recover")
    assert client.get("/health").status_code == 200
