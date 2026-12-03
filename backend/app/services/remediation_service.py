from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import Incident, RemediationJob, SecurityFinding, User
from backend.app.services.audit_service import log_audit
from remediation.actions import ACTION_REGISTRY

try:
    from backend.app.services.scanner_service import run_security_scan
except ImportError:
    def run_security_scan(*args, **kwargs):
        return None


def create_remediation_request(
    db: Session,
    user: User,
    action_type: str,
    incident_id: Optional[int] = None,
    finding_id: Optional[int] = None,
    notes: Optional[str] = None,
) -> RemediationJob:
    # 1. Validate action is strictly in allowlist
    if action_type not in ACTION_REGISTRY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action '{action_type}' is not permitted. Must be an allowlisted action.",
        )

    target_name = "System"

    # 2. Prevent duplicate pending requests
    if incident_id:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail="Incident not found")
        target_name = f"Incident #{incident.id}: {incident.title}"
        existing = db.query(RemediationJob).filter(
            RemediationJob.incident_id == incident_id,
            RemediationJob.status.in_(["pending", "approved", "executing"]),
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="A remediation job is already pending for this incident.")

    if finding_id:
        finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
        if not finding:
            raise HTTPException(status_code=404, detail="Security finding not found")
        target_name = f"Finding #{finding.id}: {finding.rule_id} ({finding.rule_name})"
        existing = db.query(RemediationJob).filter(
            RemediationJob.finding_id == finding_id,
            RemediationJob.status.in_(["pending", "approved", "executing"]),
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="A remediation job is already pending for this finding.")

    job = RemediationJob(
        incident_id=incident_id,
        finding_id=finding_id,
        target_resource=target_name,
        action_type=action_type,
        status="pending",
        requested_by=user.id,
        error_details=notes,
        created_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    log_audit(
        db,
        actor_id=user.id,
        actor_email=user.email,
        action="REMEDIATION_REQUESTED",
        target=target_name,
        result="success",
        details=f"Action: {action_type}. Job ID: {job.id}",
    )
    return job


def approve_remediation_job(
    db: Session,
    admin_user: User,
    job_id: int,
    approved: bool = True,
    comment: Optional[str] = None,
) -> RemediationJob:
    job = db.query(RemediationJob).filter(RemediationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Remediation job not found")

    if job.status not in ["pending"]:
        raise HTTPException(status_code=400, detail=f"Job cannot be approved in current status: {job.status}")

    job.approved_by = admin_user.id
    if approved:
        job.status = "approved"
        action_name = "REMEDIATION_APPROVED"
        res_label = "success"
    else:
        job.status = "failed"
        job.error_details = f"Rejected by admin: {comment or 'No comment'}"
        action_name = "REMEDIATION_REJECTED"
        res_label = "rejected"

    db.commit()
    db.refresh(job)

    log_audit(
        db,
        actor_id=admin_user.id,
        actor_email=admin_user.email,
        action=action_name,
        target=job.target_resource,
        result=res_label,
        details=f"Job #{job.id}. Comment: {comment or 'None'}",
    )
    return job
