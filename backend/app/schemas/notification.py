from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    channel: str
    recipient_email: str
    subject: str
    body: str
    status: str
    provider_id: str | None
    attempts: int
    last_error: str | None
    entity_type: str | None
    entity_id: str | None
    created_at: datetime
    sent_at: datetime | None


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
