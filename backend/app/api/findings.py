from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_admin
from backend.app.models.models import SecurityFinding, RemediationJob, Resource, User
from backend.app.schemas.schemas import (
    ConfigDiffResponse,
    SecurityFindingCreate,
    SecurityFindingResponse,
    SecurityFindingStatusUpdate,
    SecurityPolicyResponse,
    SecurityScanRequest,
    SecurityScanResponse,
    RemediationRequest,
    RemediationJobResponse,
)
from backend.app.services.audit_service import log_audit
from backend.app.services.remediation_service import create_remediation_request
from backend.app.services.scanner_service import (
    DEFAULT_TARGET_PATH,
    compute_config_diff,
    load_policies,
    reset_sample_config,
    run_security_scan,
)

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


@router.get("/policies", response_model=List[SecurityPolicyResponse])
def list_security_policies(
    current_user: User = Depends(get_current_user),
):
    """Return declarative OWASP/CIS rules defined in security-rules/policies.yaml."""
    return load_policies()


@router.post("/scan", response_model=SecurityScanResponse)
def trigger_security_scan(
    target_file: Optional[str] = None,
    payload: Optional[SecurityScanRequest] = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trigger an on-demand OWASP/CIS static scan of cloud configuration YAML."""
    body_target = payload.target_file if payload else None
    file_to_scan = target_file or body_target or DEFAULT_TARGET_PATH
    return run_security_scan(
        db=db,
        target_file=file_to_scan,
        actor_email=current_user.email,
        actor_id=current_user.id,
    )


@router.post("/reset-sample")
def reset_sample_configuration(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reset target_infrastructure.yaml back to its vulnerable baseline and re-scan."""
    if not reset_sample_config():
        raise HTTPException(status_code=500, detail="Could not reset sample config file.")

    scan_result = run_security_scan(
        db=db,
        target_file=DEFAULT_TARGET_PATH,
        actor_email=current_user.email,
        actor_id=current_user.id,
    )
    return {
        "status": "success",
        "message": "Sample configuration reset to vulnerable baseline",
        "scan_result": scan_result,
    }


@router.get("/diff", response_model=ConfigDiffResponse)
def preview_config_diff(
    target_file: Optional[str] = None,
    current_user: User = Depends(get_current_user),
):
    """Preview unified YAML diff between active config and hardened reference."""
    return compute_config_diff(target_path=target_file or DEFAULT_TARGET_PATH)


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
    return create_remediation_request(
        db=db,
        user=current_user,
        action_type=payload.action_type,
        finding_id=finding_id,
        notes=payload.notes,
    )
