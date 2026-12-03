import re
from datetime import datetime, timezone
from typing import Any, Dict, List
import httpx
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import Incident, Metric, Resource, SecurityFinding


def parse_prometheus_metrics(raw_text: str) -> Dict[str, float]:
    """Parse Prometheus plain-text exposition metrics into a float dictionary."""
    metrics: Dict[str, float] = {}
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)\s+([0-9\.]+)$", line)
        if match:
            metrics[match.group(1)] = float(match.group(2))
    return metrics
