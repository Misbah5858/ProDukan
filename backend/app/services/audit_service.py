from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent
from app.repositories.audit_repository import count_audit_events, list_audit_events
from app.schemas.audit import AuditEventListResponse, AuditEventResponse


class AuditService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _normalize(value: datetime | None) -> datetime | None:
        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=UTC)

    @staticmethod
    def _to_response(event: AuditEvent) -> AuditEventResponse:
        return AuditEventResponse(
            id=event.id,
            shop_id=event.shop_id,
            actor_user_id=event.actor_user_id,
            event_type=event.event_type,
            outcome=event.outcome,
            entity_type=event.entity_type,
            entity_id=event.entity_id,
            metadata=event.metadata_json,
            created_at=event.created_at,
        )

    def list_events(
        self,
        *,
        shop_id: str,
        event_type: str | None = None,
        outcome: str | None = None,
        entity_type: str | None = None,
        entity_id: str | None = None,
        actor_user_id: str | None = None,
        created_from: datetime | None = None,
        created_to: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> AuditEventListResponse:
        filters = {
            "shop_id": shop_id,
            "event_type": event_type,
            "outcome": outcome,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "actor_user_id": actor_user_id,
            "created_from": self._normalize(created_from),
            "created_to": self._normalize(created_to),
        }
        total = count_audit_events(self.db, **filters)
        events = list_audit_events(self.db, limit=limit, offset=offset, **filters)
        return AuditEventListResponse(
            items=[self._to_response(event) for event in events],
            total=total,
        )
