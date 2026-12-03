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


def get_severity_counts(db: Session) -> Dict[str, Dict[str, int]]:
    """Aggregate open incident and finding severities in single GROUP BY SQL queries."""
    inc_rows = (
        db.query(Incident.severity, func.count(Incident.id))
        .filter(Incident.status != "resolved")
        .group_by(Incident.severity)
        .all()
    )
    find_rows = (
        db.query(SecurityFinding.severity, func.count(SecurityFinding.id))
        .filter(SecurityFinding.status == "open")
        .group_by(SecurityFinding.severity)
        .all()
    )
    base = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    inc_counts = dict(base)
    for sev, count in inc_rows:
        inc_counts[sev] = count
    find_counts = dict(base)
    for sev, count in find_rows:
        find_counts[sev] = count
    return {"incidents": inc_counts, "findings": find_counts}


def get_database_posture_summary(db: Session) -> dict:
    total_resources = db.query(func.count(Resource.id)).scalar() or 0
    healthy_resources = (
        db.query(func.count(Resource.id)).filter(Resource.status == "healthy").scalar() or 0
    )
    open_incidents = (
        db.query(func.count(Incident.id)).filter(Incident.status != "resolved").scalar() or 0
    )
    active_findings = (
        db.query(func.count(SecurityFinding.id)).filter(SecurityFinding.status == "open").scalar() or 0
    )
    severities = get_severity_counts(db)
    return {
        "total_resources": total_resources,
        "healthy_resources": healthy_resources,
        "open_incidents": open_incidents,
        "active_findings": active_findings,
        "incident_severity_counts": severities["incidents"],
        "finding_severity_counts": severities["findings"],
    }
