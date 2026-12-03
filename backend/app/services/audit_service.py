from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from backend.app.models.models import AuditLog


def log_audit(
    db: Session,
    actor_id: Optional[int],
    actor_email: str,
    action: str,
    target: str,
    result: str,
    details: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        actor_email=actor_email,
        action=action,
        target=target,
        result=result,
        details=details,
        timestamp=datetime.now(timezone.utc),
    )
    try:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry
    except SQLAlchemyError:
        db.rollback()
        raise


from sqlalchemy import func


def get_audit_summary(db: Session) -> dict:
    total = db.query(func.count(AuditLog.id)).scalar() or 0
    result_rows = db.query(AuditLog.result, func.count(AuditLog.id)).group_by(AuditLog.result).all()
    action_rows = db.query(AuditLog.action, func.count(AuditLog.id)).group_by(AuditLog.action).all()
    return {
        "total_events": total,
        "by_result": {row[0]: row[1] for row in result_rows},
        "by_action": {row[0]: row[1] for row in action_rows},
    }
