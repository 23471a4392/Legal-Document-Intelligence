from sqlalchemy.orm import Session
from app.db.models import ActivityLog


def log_activity(db: Session, user_id: str, action: str, target_name: str, details: str = "") -> None:
    entry = ActivityLog(
        user_id=user_id,
        action=action,
        target_name=target_name,
        details=details,
    )
    db.add(entry)
    db.commit()
