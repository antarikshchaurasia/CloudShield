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
    print("CloudShield Telemetry & Deduplication Benchmark Harness initialized.")


if __name__ == "__main__":
    run_evaluation_suite()
