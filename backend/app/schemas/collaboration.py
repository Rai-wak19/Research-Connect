from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class CollaborationRequestCreate(BaseModel):
    receiver_id: UUID
    message: Optional[str] = Field(default=None, max_length=1000)


class CollaborationRequestOut(BaseModel):
    id: UUID
    sender_id: UUID
    receiver_id: UUID
    sender_name: str
    sender_role: str
    sender_institution: Optional[str] = None
    receiver_name: str
    receiver_role: str
    receiver_institution: Optional[str] = None
    message: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime


class NotificationOut(BaseModel):
    id: UUID
    event_type: str
    title: str
    message: str
    link: Optional[str] = None
    is_read: bool
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class NotificationListOut(BaseModel):
    unread_count: int
    items: List[NotificationOut]

