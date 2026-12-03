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
