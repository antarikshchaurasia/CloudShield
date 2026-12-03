from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import Incident, RemediationJob, SecurityFinding, User
from backend.app.services.audit_service import log_audit
from remediation.actions import ACTION_REGISTRY

# Optional scanner hook (provided when Member 3 policy module is present)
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
    if action_type not in ACTION_REGISTRY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Action '{action_type}' is not permitted. Must be an allowlisted action.",
        )

    target_name = "System"
    if incident_id:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if not incident:
            raise HTTPException(status_code=404, detail="Incident not found")
        target_name = f"Incident #{incident.id}: {incident.title}"

    if finding_id:
        finding = db.query(SecurityFinding).filter(SecurityFinding.id == finding_id).first()
        if not finding:
            raise HTTPException(status_code=404, detail="Security finding not found")
        target_name = f"Finding #{finding.id}: {finding.rule_id} ({finding.rule_name})"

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
    return job
