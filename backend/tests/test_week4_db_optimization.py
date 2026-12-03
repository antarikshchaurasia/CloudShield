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
