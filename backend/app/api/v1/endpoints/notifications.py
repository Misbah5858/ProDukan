from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps.auth import AuthenticatedActor, require_actor_roles
from app.core.database import get_db
from app.schemas.notification import NotificationListResponse, NotificationResponse
from app.services.notification_service import (
    count_notifications,
    list_notifications,
)


router = APIRouter()


@router.get("", response_model=NotificationListResponse)
def list_notifications_endpoint(
    event_type: str | None = Query(default=None, max_length=80),
    status: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    """Return this shop's notification delivery history, newest first."""
    filters = {"event_type": event_type, "status": status}
    total = count_notifications(db, shop_id=actor.shop_id, **filters)
    rows = list_notifications(
        db, shop_id=actor.shop_id, limit=limit, offset=offset, **filters
    )
    return NotificationListResponse(
        items=[NotificationResponse.model_validate(row) for row in rows],
        total=total,
    )
