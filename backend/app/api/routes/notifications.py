from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select, update
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.models.collaboration import Notification
from app.database.models.user import Profile
from app.database.session import get_db
from app.schemas.collaboration import NotificationListOut, NotificationOut
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListOut)
def list_notifications(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(40)
    ).all()
    unread = sum(1 for n in rows if not n.is_read)
    return NotificationListOut(
        unread_count=unread,
        items=[
            NotificationOut(
                id=n.id,
                event_type=n.event_type,
                title=n.title,
                message=n.message,
                link=n.link,
                is_read=n.is_read,
                metadata=n.metadata_json or {},
                created_at=n.created_at,
            )
            for n in rows
        ],
    )


@router.post("/{notification_id}/read", response_model=MessageResponse)
def mark_read(
    notification_id: UUID,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.get(Notification, notification_id)
    if notif is None or notif.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return MessageResponse(message="Notification marked as read")


@router.post("/read-all", response_model=MessageResponse)
def mark_all_read(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        update(Notification)
        .where(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    db.commit()
    return MessageResponse(message="All notifications marked as read")

