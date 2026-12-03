from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_admin
from backend.app.models.models import SecurityFinding, RemediationJob, Resource, User
from backend.app.schemas.schemas import (
    SecurityFindingCreate,
    SecurityFindingResponse,
    SecurityFindingStatusUpdate,
    RemediationRequest,
    RemediationJobResponse,
)
from backend.app.services.audit_service import log_audit

router = APIRouter(prefix="/api/findings", tags=["Security Findings"])


@router.get("", response_model=List[SecurityFindingResponse])
def list_findings(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    severity: Optional[str] = None,
    rule_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(SecurityFinding)
    if status:
        query = query.filter(SecurityFinding.status == status)
    if severity:
        query = query.filter(SecurityFinding.severity == severity)
    if rule_id:
        query = query.filter(SecurityFinding.rule_id == rule_id)
    return query.order_by(SecurityFinding.id.asc()).offset(skip).limit(limit).all()


@router.get("/{finding_id}", response_model=SecurityFindingResponse)
def get_finding(
    finding_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Security finding not found")
    return finding


@router.post("", response_model=SecurityFindingResponse)
def create_or_update_finding(
    payload: SecurityFindingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if payload.resource_id is not None:
        res = db.query(Resource).filter(Resource.id == payload.resource_id).first()
        if not res:
            raise HTTPException(status_code=404, detail="Referenced resource not found")

    existing = db.query(SecurityFinding).filter(
        SecurityFinding.rule_id == payload.rule_id,
        SecurityFinding.target_file == payload.target_file,
    ).first()
    now = datetime.now(timezone.utc)
    if existing:
        existing.evidence = payload.evidence
        existing.recommendation = payload.recommendation
        existing.severity = payload.severity
        existing.status = "open"
        existing.last_observed = now
        db.commit()
        db.refresh(existing)
        return existing

    finding = SecurityFinding(
        rule_id=payload.rule_id,
        rule_name=payload.rule_name,
        severity=payload.severity,
        resource_id=payload.resource_id,
        target_file=payload.target_file,
        evidence=payload.evidence,
        recommendation=payload.recommendation,
        status="open",
        first_detected=now,
        last_observed=now,
    )
    db.add(finding)
    db.commit()
    db.refresh(finding)
    return finding


@router.patch("/{finding_id}/status", response_model=SecurityFindingResponse)
def update_finding_status(
    finding_id: int,
    payload: SecurityFindingStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if payload.status not in {"open", "resolved"}:
        raise HTTPException(status_code=400, detail="Status must be 'open' or 'resolved'")
    finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Security finding not found")

    finding.status = payload.status
    finding.last_observed = datetime.now(timezone.utc)
    db.commit()
    db.refresh(finding)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="FINDING_STATUS_UPDATED",
        target=f"Finding #{finding.id}: {finding.rule_id}",
        result="success",
        details=f"Status updated to {finding.status}",
    )
    return finding


@router.post("/{finding_id}/remediation-requests", response_model=RemediationJobResponse)
def request_finding_remediation(
    finding_id: int,
    payload: RemediationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
    if not finding:
        raise HTTPException(status_code=404, detail="Security finding not found")

    existing = db.query(RemediationJob).filter(
        RemediationJob.finding_id == finding_id,
        RemediationJob.status.in_(["pending", "approved", "executing"]),
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="A remediation job is already pending for this finding.")

    target_name = f"Finding #{finding.id}: {finding.rule_id} ({finding.rule_name})"
    job = RemediationJob(
        finding_id=finding.id,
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
