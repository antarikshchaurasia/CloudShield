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
