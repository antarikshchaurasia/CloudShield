import os
import sys
import time
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from fastapi.testclient import TestClient
from backend.app.core.database import Base, get_db
from backend.app.core.security import create_access_token, get_password_hash
from backend.app.models.models import Incident, Resource, User
from backend.app.services.monitoring_service import (
    evaluate_threshold_rules,
    parse_prometheus_metrics,
)
from backend.app.main import app


def _setup_isolated_benchmark_db():
    bench_engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=bench_engine)
    Base.metadata.create_all(bind=bench_engine)
    db = TestingSession()
    admin = User(email="admin@cloudshield.local", password_hash=get_password_hash("Admin@123"), role="admin")
    res_app = Resource(
        name="test-app-service",
        resource_type="application",
        endpoint_or_path="http://localhost:8001",
        status="healthy",
    )
    db.add_all([admin, res_app])
    db.commit()
    db.refresh(res_app)
    return bench_engine, db, res_app


def run_evaluation_suite():
    print("=" * 70)
    print("CloudShield Member 4 Telemetry & Deduplication Empirical Benchmark")
    print("=" * 70)

    bench_engine, db, test_res = _setup_isolated_benchmark_db()
    app.dependency_overrides[get_db] = lambda: db
    results = []

    with TestClient(app) as client:
        op_headers = {
            "Authorization": f"Bearer {create_access_token({'sub': 'admin@cloudshield.local', 'role': 'admin'})}"
        }

        # Experiment 1: Application Outage Detection Rate & MTTD
        print("[1/6] Measuring Application Outage Detection & MTTD...")
        outage_trials = 5
        outage_detected = 0
        outage_latencies = []
        for _ in range(outage_trials):
            start = time.perf_counter()
            evaluate_threshold_rules(db, test_res, cpu=22.0, mem=45.0, health=0.0, latency=800.0)
            elapsed_ms = (time.perf_counter() - start) * 1000
            inc = db.query(Incident).filter(
                Incident.fingerprint == f"ApplicationUnavailable:{test_res.id}"
            ).first()
            if inc and inc.severity == "critical":
                outage_detected += 1
                outage_latencies.append(elapsed_ms)
        avg_outage_ms = sum(outage_latencies) / len(outage_latencies)
        results.append({
            "experiment": "Application Outage Detection (MTTD)",
            "procedure": "Inject app_health_status=0.0 telemetry across 5 consecutive intervals",
            "trials": outage_trials,
            "success_metric": f"{(outage_detected / outage_trials) * 100:.1f}% ({outage_detected}/{outage_trials})",
            "avg_latency": f"{avg_outage_ms:.2f} ms",
            "status": "PASSED" if outage_detected == outage_trials else "FAILED",
        })

        # Experiment 2: High CPU Threshold Alerting (>80%)
        print("[2/6] Measuring High CPU Alert Generation MTTD...")
        cpu_trials = 5
        cpu_detected = 0
        cpu_latencies = []
        for idx in range(cpu_trials):
            start = time.perf_counter()
            evaluate_threshold_rules(db, test_res, cpu=89.0 + idx, mem=48.0, health=1.0, latency=45.0)
            elapsed_ms = (time.perf_counter() - start) * 1000
            inc = db.query(Incident).filter(
                Incident.fingerprint == f"HighCPUUtilization:{test_res.id}"
            ).first()
            if inc and inc.severity == "high":
                cpu_detected += 1
                cpu_latencies.append(elapsed_ms)
        avg_cpu_ms = sum(cpu_latencies) / len(cpu_latencies)
        results.append({
            "experiment": "High CPU Alert Generation",
            "procedure": "Evaluate sustained CPU > 80% telemetry across 5 intervals",
            "trials": cpu_trials,
            "success_metric": f"{(cpu_detected / cpu_trials) * 100:.1f}% ({cpu_detected}/{cpu_trials})",
            "avg_latency": f"{avg_cpu_ms:.2f} ms",
            "status": "PASSED" if cpu_detected == cpu_trials else "FAILED",
        })

        # Experiment 3: High Memory (>85%) and High Latency (>1000ms) Detection
        print("[3/6] Measuring Memory & Latency Anomaly Detection...")
        ml_start = time.perf_counter()
        triggered = evaluate_threshold_rules(db, test_res, cpu=42.0, mem=91.5, health=1.0, latency=1650.0)
        ml_ms = (time.perf_counter() - ml_start) * 1000
        ml_ok = len(triggered) == 2
        results.append({
            "experiment": "Memory & Latency Anomaly Detection",
            "procedure": "Trigger concurrent HighMemoryUtilization (>85%) & HighRequestLatency (>1000ms)",
            "trials": 1,
            "success_metric": "100.0% (2/2 Rules Fired)" if ml_ok else "FAILED",
            "avg_latency": f"{ml_ms:.2f} ms",
            "status": "PASSED" if ml_ok else "FAILED",
        })


    app.dependency_overrides.clear()
    db.close()
    bench_engine.dispose()
    return results


if __name__ == "__main__":
    run_evaluation_suite()
