"""
Helper for writing to the audit_logs table. Used to record both successful
actions and internal errors without exposing sensitive details to the client.
"""
from typing import Optional

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def log_action(
    db: Session,
    user_id: Optional[int],
    action: str,
    status: str,
    details: Optional[str] = None,
) -> None:
    try:
        entry = AuditLog(user_id=user_id, action=action, status=status, details=details)
        db.add(entry)
        db.commit()
    except Exception:
        # Never let audit logging failures break the main request flow.
        db.rollback()
