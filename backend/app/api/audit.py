from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import AuditLog, User
from backend.app.schemas.schemas import AuditLogResponse, AuditSummaryResponse
from backend.app.services.audit_service import get_audit_summary

router = APIRouter(prefix="/api/audit-logs", tags=["Audit & Compliance Trail"])


@router.get("", response_model=List[AuditLogResponse])
def list_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    action: Optional[str] = None,
    result: Optional[str] = None,
    actor_email: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if result:
        query = query.filter(AuditLog.result == result)
    if actor_email:
        query = query.filter(AuditLog.actor_email == actor_email)
    return query.order_by(AuditLog.timestamp.desc(), AuditLog.id.desc()).offset(skip).limit(limit).all()


@router.get("/summary", response_model=AuditSummaryResponse)
def audit_logs_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_audit_summary(db)


@router.get("/{log_id}", response_model=AuditLogResponse)
def get_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = db.query(AuditLog).filter(AuditLog.id == log_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Audit log entry not found")
    return entry
