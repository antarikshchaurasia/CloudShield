import importlib.util
from pathlib import Path
import yaml
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
_TEST_APP_MODULE = None


def _load_test_app():
    global _TEST_APP_MODULE
    if _TEST_APP_MODULE is None:
        app_file = REPO_ROOT / "test-app" / "app.py"
        spec = importlib.util.spec_from_file_location("cloudshield_test_app", app_file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _TEST_APP_MODULE = module
    return _TEST_APP_MODULE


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


def test_monitoring_api_endpoints_and_webhook_dedup(client, operator_headers, db_session):
    from unittest.mock import patch
    from backend.app.models.models import Incident

    with patch("backend.app.api.monitoring.collect_telemetry_snapshot") as mock_collect:
        mock_collect.return_value = {
            "timestamp": "2026-12-03T07:00:00Z",
            "cpu_usage": 26.0,
            "memory_usage": 44.0,
            "latency_ms": 35.0,
            "error_rate": 0.0,
            "app_health": 1.0,
        }
        r_col = client.post("/api/monitoring/collect", headers=operator_headers)
        assert r_col.status_code == 200
        assert r_col.json()["cpu_usage"] == 26.0

        r_sum = client.get("/api/monitoring/summary", headers=operator_headers)
        assert r_sum.status_code == 200
        assert "total_resources" in r_sum.json()

        r_sim = client.post("/api/monitoring/simulate", json={"mode": "high_cpu"}, headers=operator_headers)
        assert r_sim.status_code == 200
        assert r_sim.json()["current_mode"] == "high_cpu"

    webhook_payload = {
        "alerts": [
            {
                "status": "firing",
                "labels": {"alertname": "ApplicationUnavailable", "severity": "critical"},
                "annotations": {"summary": "Probe 500"},
            },
            {
                "status": "firing",
                "labels": {"alertname": "ApplicationUnavailable", "severity": "critical"},
                "annotations": {"summary": "Probe 500 repeated"},
            },
        ]
    }
    r_hook = client.post("/api/monitoring/webhook", json=webhook_payload)
    assert r_hook.status_code == 200
    assert r_hook.json()["firing_processed"] == 2
    assert db_session.query(Incident).filter(Incident.title == "Prometheus Alert: ApplicationUnavailable").count() == 1


def test_resolved_incident_allows_fresh_fingerprint_recreation(db_session):
    from backend.app.models.models import Incident, Resource
    from backend.app.services.monitoring_service import evaluate_threshold_rules

    res = db_session.query(Resource).first()
    evaluate_threshold_rules(db_session, res, cpu=94.0, mem=40.0, health=1.0, latency=30.0)
    first = db_session.query(Incident).filter(Incident.fingerprint == f"HighCPUUtilization:{res.id}").first()
    first.status = "resolved"
    db_session.commit()

    evaluate_threshold_rules(db_session, res, cpu=95.0, mem=40.0, health=1.0, latency=30.0)
    all_cpu = db_session.query(Incident).filter(Incident.fingerprint == f"HighCPUUtilization:{res.id}").all()
    assert len(all_cpu) == 2


def test_webhook_ignores_non_firing_alerts(client, db_session):
    from backend.app.models.models import Incident

    before = db_session.query(Incident).count()
    res = client.post(
        "/api/monitoring/webhook",
        json={
            "alerts": [
                {
                    "status": "resolved",
                    "labels": {"alertname": "HighCPUUtilization", "severity": "high"},
                    "annotations": {"summary": "Recovered"},
                }
            ]
        },
    )
    assert res.status_code == 200
    assert res.json()["firing_processed"] == 0
    assert db_session.query(Incident).count() == before


def test_prometheus_and_alert_rules_yaml_valid():
    prom_cfg = yaml.safe_load((REPO_ROOT / "monitoring" / "prometheus.yml").read_text(encoding="utf-8"))
    assert prom_cfg["global"]["scrape_interval"] == "5s"
    jobs = {j["job_name"] for j in prom_cfg["scrape_configs"]}
    assert {"test-app", "cloudshield-backend"}.issubset(jobs)

    rules_cfg = yaml.safe_load((REPO_ROOT / "monitoring" / "alert_rules.yml").read_text(encoding="utf-8"))
    rule_names = {r["alert"] for r in rules_cfg["groups"][0]["rules"]}
    assert rule_names == {
        "ApplicationUnavailable",
        "HighCPUUtilization",
        "HighMemoryUtilization",
        "HighErrorRate",
        "HighRequestLatency",
    }
