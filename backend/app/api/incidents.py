from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_admin
from backend.app.models.models import Incident, RemediationJob, Resource, User
from backend.app.schemas.schemas import (
    IncidentCreate,
    IncidentResponse,
    IncidentAcknowledge,
    RemediationRequest,
    RemediationJobResponse,
)
from backend.app.services.audit_service import log_audit

router = APIRouter(prefix="/api/incidents", tags=["Incidents & Alerts"])


@router.get("", response_model=List[IncidentResponse])
def list_incidents(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    severity: Optional[str] = None,
    resource_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    if severity:
        query = query.filter(Incident.severity == severity)
    if resource_id is not None:
        query = query.filter(Incident.resource_id == resource_id)
    return query.order_by(Incident.created_at.desc(), Incident.id.desc()).offset(skip).limit(limit).all()


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident


@router.post("", response_model=IncidentResponse)
def create_incident(
    payload: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.resource_id is not None:
        res = db.query(Resource).filter(Resource.id == payload.resource_id).first()
        if not res:
            raise HTTPException(status_code=404, detail="Referenced resource not found")

    existing = db.query(Incident).filter(
        Incident.fingerprint == payload.fingerprint,
        Incident.status.in_(["open", "acknowledged"]),
    ).first()
    if existing:
        existing.evidence = payload.evidence or existing.evidence
        db.commit()
        db.refresh(existing)
        return existing

    incident = Incident(
        fingerprint=payload.fingerprint,
        resource_id=payload.resource_id,
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        status="open",
        evidence=payload.evidence,
        recommended_action=payload.recommended_action,
        created_at=datetime.now(timezone.utc),
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="INCIDENT_CREATED",
        target=f"Incident #{incident.id}: {incident.title}",
        result="success",
        details=f"Fingerprint={incident.fingerprint}, severity={incident.severity}",
    )
    return incident


@router.post("/{incident_id}/acknowledge", response_model=IncidentResponse)
def acknowledge_incident(
    incident_id: int,
    payload: IncidentAcknowledge,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == "resolved":
        raise HTTPException(status_code=400, detail="Resolved incidents cannot be acknowledged")

    incident.status = payload.status or "acknowledged"
    db.commit()
    db.refresh(incident)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="INCIDENT_ACKNOWLEDGED",
        target=f"Incident #{incident.id}: {incident.title}",
        result="success",
        details=payload.notes or "Acknowledged by operator",
    )
    return incident


@router.post("/{incident_id}/resolve", response_model=IncidentResponse)
def resolve_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    incident.status = "resolved"
    incident.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(incident)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="INCIDENT_RESOLVED",
        target=f"Incident #{incident.id}: {incident.title}",
        result="success",
        details="Marked resolved by admin",
    )
    return incident


@router.post("/{incident_id}/remediation-requests", response_model=RemediationJobResponse)
def request_incident_remediation(
    incident_id: int,
    payload: RemediationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    existing = db.query(RemediationJob).filter(
        RemediationJob.incident_id == incident_id,
        RemediationJob.status.in_(["pending", "approved", "executing"]),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="A remediation job is already pending for this incident.")

    target_name = f"Incident #{incident.id}: {incident.title}"
    job = RemediationJob(
        incident_id=incident.id,
        target_resource=target_name,
        action_type=payload.action_type,
        status="pending",
        requested_by=current_user.id,
        error_details=payload.notes,
        created_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="REMEDIATION_REQUESTED",
        target=target_name,
        result="success",
        details=f"Action: {payload.action_type}. Job ID: {job.id}",
    )
    return job
