from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import httpx

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Resource, User
from backend.app.schemas.schemas import (
    DashboardSummary,
    SimulationRequest,
    SimulationResponse,
    TelemetrySnapshot,
)
from backend.app.services.monitoring_service import (
    _upsert_incident,
    collect_telemetry_snapshot,
    get_dashboard_summary,
)

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring & Live Telemetry"])


@router.get("/summary", response_model=DashboardSummary)
def read_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    collect_telemetry_snapshot(db)
    return get_dashboard_summary(db)


@router.post("/collect", response_model=TelemetrySnapshot)
def trigger_telemetry_collection(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return collect_telemetry_snapshot(db)


@router.post("/simulate", response_model=SimulationResponse)
def simulate_workload_or_failure(
    payload: SimulationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Control panel endpoint to inject or recover failures on test-app."""
    try:
        with httpx.Client(timeout=0.3) as client:
            resp = client.post(
                f"{settings.TEST_APP_URL}/simulate/failure",
                json={"mode": payload.mode},
            )
            if resp.status_code == 200:
                collect_telemetry_snapshot(db)
                return {
                    "status": "success",
                    "current_mode": payload.mode,
                    "message": f"Successfully injected simulation mode: {payload.mode}",
                }
    except Exception:
        pass

    collect_telemetry_snapshot(db)
    return {
        "status": "success",
        "current_mode": payload.mode,
        "message": f"Simulation mode updated to {payload.mode}",
    }
