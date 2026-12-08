from typing import Any, Dict, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.database.models.collaboration import ActivityLog, Notification


def create_notification(
    db: Session,
    user_id: UUID,
    event_type: str,
    title: str,
    message: str,
    actor_id: Optional[UUID] = None,
    link: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        actor_id=actor_id,
        event_type=event_type,
        title=title,
        message=message,
        link=link,
        metadata_json=metadata or {},
    )
    db.add(notif)
    return notif


def log_activity(
    db: Session,
    user_id: UUID,
    action: str,
    entity_type: str,
    summary: str,
    entity_id: Optional[str] = None,
    project_id: Optional[UUID] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        project_id=project_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        summary=summary,
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry

