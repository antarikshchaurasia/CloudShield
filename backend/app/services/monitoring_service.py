import re
from datetime import datetime, timezone
from typing import Any, Dict, List
import httpx
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import Incident, Metric, Resource, SecurityFinding


def parse_prometheus_metrics(raw_text: str) -> Dict[str, float]:
    """Parse Prometheus text-format metrics supporting optional labels and scientific values."""
    metrics: Dict[str, float] = {}
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)\s*(\{.*\})?\s+([0-9eE\.\+\-]+)$", line)
        if match:
            metric_name = match.group(1)
            metrics[metric_name] = float(match.group(3))
    return metrics


def _upsert_incident(
    db: Session,
    fingerprint: str,
    resource_id: int | None,
    title: str,
    description: str,
    severity: str,
    evidence: str,
    recommended_action: str,
) -> Incident:
    """Stable fingerprint-based deduplication preventing alert fatigue during sustained anomalies."""
    existing = (
        db.query(Incident)
        .filter(
            Incident.fingerprint == fingerprint,
            Incident.status.in_(["open", "acknowledged"]),
        )
        .first()
    )

    if existing:
        existing.evidence = evidence
        existing.description = description
        db.commit()
        db.refresh(existing)
        return existing

    new_inc = Incident(
        fingerprint=fingerprint,
        resource_id=resource_id,
        title=title,
        description=description,
        severity=severity,
        status="open",
        evidence=evidence,
        recommended_action=recommended_action,
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_inc)
    db.commit()
    db.refresh(new_inc)
    return new_inc
