from datetime import datetime, timezone
from typing import Dict, List
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.app.models.models import Incident, Metric, Resource, SecurityFinding
from backend.app.schemas.schemas import MetricCreate


def record_metrics_batch(db: Session, entries: List[MetricCreate]) -> List[Metric]:
    now = datetime.now(timezone.utc)
    rows = [
        Metric(
            resource_id=item.resource_id,
            metric_name=item.metric_name,
            value=item.value,
            timestamp=now,
        )
        for item in entries
    ]
    db.add_all(rows)
    db.commit()
    for row in rows:
        db.refresh(row)
    return rows


def get_resource_metrics(db: Session, resource_id: int, limit: int = 100) -> List[Metric]:
    """Fetch recent metrics using composite index idx_metric_resource_timestamp."""
    return (
        db.query(Metric)
        .filter(Metric.resource_id == resource_id)
        .order_by(Metric.timestamp.desc(), Metric.id.desc())
        .limit(limit)
        .all()
    )
