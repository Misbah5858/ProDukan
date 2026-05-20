from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent


def _filters(
    *,
    shop_id: str,
    event_type: str | None,
    outcome: str | None,
    entity_type: str | None,
    entity_id: str | None,
    actor_user_id: str | None,
    created_from: datetime | None,
    created_to: datetime | None,
) -> list[Any]:
    clauses: list[Any] = [AuditEvent.shop_id == shop_id]
    if event_type:
        clauses.append(AuditEvent.event_type == event_type)
    if outcome:
        clauses.append(AuditEvent.outcome == outcome)
    if entity_type:
        clauses.append(AuditEvent.entity_type == entity_type)
    if entity_id:
        clauses.append(AuditEvent.entity_id == entity_id)
    if actor_user_id:
        clauses.append(AuditEvent.actor_user_id == actor_user_id)
    if created_from:
        clauses.append(AuditEvent.created_at >= created_from)
    if created_to:
        clauses.append(AuditEvent.created_at <= created_to)
    return clauses


def count_audit_events(db: Session, **filters: Any) -> int:
    statement = (
        select(func.count()).select_from(AuditEvent).where(*_filters(**filters))
    )
    return int(db.scalar(statement) or 0)


def list_audit_events(
    db: Session, *, limit: int, offset: int, **filters: Any
) -> list[AuditEvent]:
    statement = (
        select(AuditEvent)
        .where(*_filters(**filters))
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())
