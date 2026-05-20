from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps.auth import (
    AuthenticatedActor,
    require_actor_roles,
)
from app.core.database import get_db
from app.schemas.audit import AuditEventListResponse
from app.services.audit_service import AuditService


router = APIRouter()


@router.get("", response_model=AuditEventListResponse)
def list_audit_events(
    event_type: str | None = Query(default=None, max_length=80),
    outcome: str | None = Query(default=None, max_length=20),
    entity_type: str | None = Query(default=None, max_length=40),
    entity_id: str | None = Query(default=None, max_length=36),
    actor_user_id: str | None = Query(default=None, max_length=36),
    created_from: datetime | None = Query(default=None),
    created_to: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner"})),
    db: Session = Depends(get_db),
) -> AuditEventListResponse:
    """Return this shop's audit trail, newest first; owner only."""
    return AuditService(db).list_events(
        shop_id=actor.shop_id,
        event_type=event_type,
        outcome=outcome,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_user_id=actor_user_id,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
