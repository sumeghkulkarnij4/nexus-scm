from sqlalchemy.orm import Session
from backend.app.models.models import AuditLog, Notification


def log_audit(
    db: Session,
    organization_id: int,
    user_id: int | None,
    actor_email: str,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    details: str | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=organization_id,
            user_id=user_id,
            actor_email=actor_email,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
    )


def create_notification(
    db: Session,
    organization_id: int,
    title: str,
    message: str,
    severity: str = "info",
    module: str = "System",
    user_id: int | None = None,
) -> None:
    db.add(
        Notification(
            organization_id=organization_id,
            user_id=user_id,
            title=title,
            message=message,
            severity=severity,
            module=module,
            is_read=False,
        )
    )
