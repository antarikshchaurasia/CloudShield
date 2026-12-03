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


def evaluate_threshold_rules(
    db: Session,
    resource: Resource,
    cpu: float,
    mem: float,
    health: float,
    latency: float,
) -> List[Incident]:
    """Evaluate telemetry snapshots against threshold rules and upsert deduplicated incidents."""
    triggered: List[Incident] = []

    if health == 0.0:
        triggered.append(
            _upsert_incident(
                db=db,
                fingerprint=f"ApplicationUnavailable:{resource.id}",
                resource_id=resource.id,
                title="Critical: Application Health Probe Outage",
                description="The test application failed continuous health checks (/health returned 500 or connection refused).",
                severity="critical",
                evidence=f"app_health_status = 0.0, Resource: {resource.name}",
                recommended_action="RESTART_TEST_APP",
            )
        )

    if cpu > 80.0:
        triggered.append(
            _upsert_incident(
                db=db,
                fingerprint=f"HighCPUUtilization:{resource.id}",
                resource_id=resource.id,
                title="High CPU Utilization Alert",
                description=f"CPU utilization sustained above configured threshold at {cpu:.1f}%.",
                severity="high",
                evidence=f"cpu_usage = {cpu:.1f}% (Threshold: 80.0%)",
                recommended_action="RESTART_TEST_APP",
            )
        )

    if mem > 85.0:
        triggered.append(
            _upsert_incident(
                db=db,
                fingerprint=f"HighMemoryUtilization:{resource.id}",
                resource_id=resource.id,
                title="High Memory Utilization Alert",
                description=f"Memory utilization sustained above 85% threshold at {mem:.1f}%.",
                severity="high",
                evidence=f"memory_usage = {mem:.1f}% (Threshold: 85.0%)",
                recommended_action="RESTART_TEST_APP",
            )
        )

    if latency > 1000.0:
        triggered.append(
            _upsert_incident(
                db=db,
                fingerprint=f"HighRequestLatency:{resource.id}",
                resource_id=resource.id,
                title="Elevated HTTP Request Latency",
                description=f"Observed service response latency spiked to {latency:.1f}ms.",
                severity="medium",
                evidence=f"latency = {latency:.1f}ms (Threshold: 1000.0ms)",
                recommended_action="RESTART_TEST_APP",
            )
        )

    return triggered


def collect_telemetry_snapshot(db: Session) -> Dict[str, Any]:
    """Scrape live telemetry from test-app /metrics and /health, store Metrics, and trigger alerts."""
    resource = db.query(Resource).filter(Resource.name == "test-app-service").first()
    if not resource:
        resource = Resource(
            name="test-app-service",
            resource_type="application",
            endpoint_or_path=settings.TEST_APP_URL,
            status="healthy",
        )
        db.add(resource)
        db.commit()
        db.refresh(resource)

    cpu_val = 24.5
    mem_val = 45.2
    health_val = 1.0
    latency_val = 42.0
    error_rate = 0.0

    try:
        with httpx.Client(timeout=0.3) as client:
            resp = client.get(f"{settings.TEST_APP_URL}/metrics")
            if resp.status_code == 200:
                parsed = parse_prometheus_metrics(resp.text)
                cpu_val = parsed.get("app_cpu_usage_percent", cpu_val)
                mem_val = parsed.get("app_memory_usage_percent", mem_val)
                health_val = parsed.get("app_health_status", health_val)
                latency_val = parsed.get("app_request_latency_ms", latency_val)
            h_resp = client.get(f"{settings.TEST_APP_URL}/health")
            if h_resp.status_code != 200:
                health_val = 0.0
    except Exception:
        health_val = 0.0

    now = datetime.now(timezone.utc)
    if health_val == 0.0:
        resource.status = "unhealthy"
    elif cpu_val > 80.0 or mem_val > 85.0 or latency_val > 1000.0:
        resource.status = "degraded"
    else:
        resource.status = "healthy"
    resource.last_seen = now

    m_cpu = Metric(resource_id=resource.id, metric_name="cpu_usage", value=cpu_val, timestamp=now)
    m_mem = Metric(resource_id=resource.id, metric_name="memory_usage", value=mem_val, timestamp=now)
    m_health = Metric(resource_id=resource.id, metric_name="app_health", value=health_val, timestamp=now)
    m_lat = Metric(resource_id=resource.id, metric_name="latency_ms", value=latency_val, timestamp=now)
    db.add_all([m_cpu, m_mem, m_health, m_lat])
    db.commit()

    evaluate_threshold_rules(db, resource, cpu_val, mem_val, health_val, latency_val)

    return {
        "timestamp": now,
        "cpu_usage": cpu_val,
        "memory_usage": mem_val,
        "app_health": health_val,
        "latency_ms": latency_val,
        "error_rate": error_rate,
    }
