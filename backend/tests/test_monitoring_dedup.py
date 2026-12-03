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


def test_parse_prometheus_metrics_and_threshold_evaluation(db_session):
    from backend.app.models.models import Incident, Resource
    from backend.app.services.monitoring_service import (
        evaluate_threshold_rules,
        parse_prometheus_metrics,
    )

    sample = '''
# HELP app_cpu_usage_percent Simulated CPU utilization
# TYPE app_cpu_usage_percent gauge
app_cpu_usage_percent 91.4
app_memory_usage_percent 87.2
http_requests_total{endpoint="/health",status="200"} 12
app_health_status 1.0
app_request_latency_ms 1420.5
'''
    parsed = parse_prometheus_metrics(sample)
    assert parsed["app_cpu_usage_percent"] == 91.4
    assert parsed["app_memory_usage_percent"] == 87.2
    assert parsed["http_requests_total"] == 12.0

    res = db_session.query(Resource).first()
    triggered = evaluate_threshold_rules(
        db_session, res, cpu=91.4, mem=87.2, health=1.0, latency=1420.5
    )
    assert len(triggered) == 3
    assert db_session.query(Incident).count() == 3


def test_fingerprint_deduplication_prevents_alert_fatigue(db_session):
    from backend.app.models.models import Incident, Resource
    from backend.app.services.monitoring_service import evaluate_threshold_rules

    res = db_session.query(Resource).first()
    for step in range(10):
        evaluate_threshold_rules(
            db_session, res, cpu=88.0 + step * 0.5, mem=45.0, health=1.0, latency=40.0
        )

    matches = db_session.query(Incident).filter(
        Incident.fingerprint == f"HighCPUUtilization:{res.id}"
    ).all()
    assert len(matches) == 1
    assert "92.5%" in matches[0].evidence
