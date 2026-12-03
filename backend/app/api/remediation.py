from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_admin
from backend.app.models.models import RemediationJob, User
from backend.app.schemas.schemas import RemediationApproval, RemediationJobResponse
from backend.app.services.audit_service import log_audit

router = APIRouter(prefix="/api/remediation", tags=["Remediation Job Queue"])


@router.get("", response_model=List[RemediationJobResponse])
def list_remediation_jobs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(RemediationJob)
    if status:
        query = query.filter(RemediationJob.status == status)
    return query.order_by(RemediationJob.id.desc()).offset(skip).limit(limit).all()


@router.get("/{job_id}", response_model=RemediationJobResponse)
def get_remediation_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = db.query(RemediationJob).filter(RemediationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Remediation job not found")
    return job


@router.post("/{job_id}/approve", response_model=RemediationJobResponse)
def approve_job(
    job_id: int,
    payload: RemediationApproval,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Admin-only state transition to approve or reject a queued remediation job."""
    job = db.query(RemediationJob).filter(RemediationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Remediation job not found")
    if job.status != "pending":
        raise HTTPException(status_code=400, detail=f"Job cannot be approved in current status: {job.status}")

    job.approved_by = current_user.id
    if payload.approved:
        job.status = "approved"
        action_name = "REMEDIATION_APPROVED"
        res_label = "success"
    else:
        job.status = "failed"
        job.error_details = f"Rejected by admin: {payload.comment or 'No comment'}"
        action_name = "REMEDIATION_REJECTED"
        res_label = "rejected"

    db.commit()
    db.refresh(job)

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action=action_name,
        target=job.target_resource,
        result=res_label,
        details=f"Job #{job.id}. Comment: {payload.comment or 'None'}",
    )
    return job


@router.delete("/{job_id}")
def delete_pending_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    job = db.query(RemediationJob).filter(RemediationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Remediation job not found")
    if job.status not in {"pending", "failed"}:
        raise HTTPException(status_code=400, detail="Only pending or failed remediation jobs can be deleted")

    target = job.target_resource
    db.delete(job)
    db.commit()

    log_audit(
        db,
        actor_id=current_user.id,
        actor_email=current_user.email,
        action="REMEDIATION_JOB_DELETED",
        target=target,
        result="success",
        details=f"Deleted job #{job_id}",
    )
    return {"status": "deleted", "job_id": job_id}
