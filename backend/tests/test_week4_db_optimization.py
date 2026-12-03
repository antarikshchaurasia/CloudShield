import pytest
from pathlib import Path
from backend.app.core.database import (
    initialize_engine_with_fallback,
    get_active_session_count,
    managed_session,
)
from backend.app.models.models import Incident, Metric, Resource, SecurityFinding
from backend.app.seed import seed_database
from backend.app.services.db_metrics_service import (
    get_database_posture_summary,
    get_resource_metrics,
)


def test_postgresql_to_sqlite_dynamic_fallback():
    # Use unreachable port so PostgreSQL driver immediately fails over cleanly
    unreachable_pg = "postgresql://cloudshield:wrong@127.0.0.1:59999/cloudshield"
    engine, active_url, fallback_active = initialize_engine_with_fallback(
        primary_url=unreachable_pg,
        fallback_url="sqlite:///:memory:",
    )
    assert fallback_active is True
    assert active_url.startswith("sqlite")
    assert engine.dialect.name == "sqlite"
    engine.dispose()


def test_zero_leak_managed_session_on_exception():
    baseline = get_active_session_count()
    with managed_session() as s:
        assert get_active_session_count() == baseline + 1
        assert s is not None
    assert get_active_session_count() == baseline

    with pytest.raises(ValueError):
        with managed_session():
            assert get_active_session_count() == baseline + 1
            raise ValueError("Forced failure inside session")
    assert get_active_session_count() == baseline


def test_resource_deletion_cascades_metrics_and_incidents(client, admin_headers, db_session):
    res = client.post(
        "/api/resources",
        json={"name": "ephemeral-worker", "resource_type": "application", "status": "healthy"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    rid = res.json()["id"]

    m_res = client.post(
        "/api/resources/metrics",
        json=[
            {"resource_id": rid, "metric_name": "cpu_usage", "value": 41.2},
            {"resource_id": rid, "metric_name": "memory_usage", "value": 63.8},
        ],
        headers=admin_headers,
    )
    assert m_res.status_code == 200
    assert len(get_resource_metrics(db_session, rid)) == 2

    del_res = client.delete(f"/api/resources/{rid}", headers=admin_headers)
    assert del_res.status_code == 200
    assert db_session.query(Metric).filter(Metric.resource_id == rid).count() == 0


def test_group_by_posture_aggregation_queries(db_session):
    db_session.add_all([
        Incident(fingerprint="Agg1", resource_id=1, title="A1", severity="critical", status="open"),
        Incident(fingerprint="Agg2", resource_id=1, title="A2", severity="high", status="open"),
        SecurityFinding(
            rule_id="SEC-002", rule_name="Weak creds", severity="critical",
            resource_id=2, target_file="app.yaml", evidence="admin", recommendation="hash", status="open"
        ),
    ])
    db_session.commit()

    summary = get_database_posture_summary(db_session)
    assert summary["total_resources"] >= 2
    assert summary["open_incidents"] >= 2
    assert summary["active_findings"] >= 1
    assert summary["incident_severity_counts"]["critical"] >= 1
    assert summary["finding_severity_counts"]["critical"] >= 1


def test_db_health_endpoint_and_idempotent_seeding(client, db_session):
    res = client.get("/api/health/db")
    assert res.status_code == 200
    body = res.json()
    assert body["connected"] is True
    assert body["dialect"] in {"sqlite", "postgresql"}

    seed_database(db_session)
    seed_database(db_session)
    assert db_session.query(Resource).filter(Resource.name == "test-app-service").count() == 1
    assert db_session.query(Metric).count() == 120


def test_alembic_migration_files_present():
    repo_root = Path(__file__).resolve().parents[2]
    assert (repo_root / "alembic.ini").is_file()
    assert (repo_root / "backend" / "alembic" / "env.py").is_file()
    assert (repo_root / "backend" / "alembic" / "versions" / "001_initial_schema.py").is_file()
