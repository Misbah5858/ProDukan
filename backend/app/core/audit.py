"""Append-only audit trail.

`record_audit_event` adds the row to the caller's session so the audit row and
the mutation commit or roll back together. Failure paths call
`record_failed_audit_event`, which commits the row on its own session because the
mutation transaction is (or will be) rolled back.
"""

import json
import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.audit_event import AuditEvent


audit_logger = logging.getLogger("produkan.audit")

REDACTED = "[redacted]"
SENSITIVE_KEYS = frozenset(
    {
        "address",
        "authorization",
        "contact_email",
        "contact_phone",
        "customer_name",
        "customer_phone",
        "email",
        "full_name",
        "password",
        "password_hash",
        "phone",
        "refresh_token",
        "token",
        "access_token",
    }
)
MAX_METADATA_STRING = 500


def _redact(value: Any, key: str | None = None) -> Any:
    if key is not None and key.lower() in SENSITIVE_KEYS:
        return REDACTED
    if isinstance(value, dict):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    if isinstance(value, str):
        return value[:MAX_METADATA_STRING]
    return value


def _infer_entity(
    event_type: str, metadata: dict[str, Any], shop_id: str | None, actor_user_id: str | None
) -> tuple[str | None, str | None]:
    if event_type.startswith(("inventory.item_", "inventory.stock_")):
        return "inventory_item", metadata.get("item_id")
    if event_type.startswith("sales.order"):
        return "sales_order", metadata.get("order_id")
    if event_type.startswith("payroll.entry"):
        return "payroll_entry", metadata.get("entry_id")
    if event_type.startswith("payroll.employee"):
        return "employee", metadata.get("employee_id")
    if event_type == "shop.profile_update":
        return "shop", shop_id
    if event_type.startswith("shop.member"):
        return "user", metadata.get("member_id")
    if event_type.startswith("website."):
        return "shop_website", shop_id
    if event_type.startswith("auth."):
        return "user", actor_user_id
    return None, None


def _write_log(event_type: str, outcome: str, shop_id: str | None, actor_user_id: str | None, metadata: dict) -> None:
    audit_logger.info(
        json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event_type": event_type,
                "outcome": outcome,
                "shop_id": shop_id,
                "actor_user_id": actor_user_id,
                "metadata": metadata,
            },
            separators=(",", ":"),
            default=str,
        )
    )


def _build_event(
    *,
    event_type: str,
    outcome: str,
    shop_id: str | None,
    actor_user_id: str | None,
    metadata: dict[str, Any] | None,
    entity_type: str | None,
    entity_id: str | None,
) -> AuditEvent:
    safe_metadata = _redact(metadata or {})
    inferred_type, inferred_id = _infer_entity(
        event_type, safe_metadata, shop_id, actor_user_id
    )
    _write_log(event_type, outcome, shop_id, actor_user_id, safe_metadata)
    return AuditEvent(
        shop_id=shop_id,
        actor_user_id=actor_user_id,
        event_type=event_type,
        outcome=outcome,
        entity_type=entity_type or inferred_type,
        entity_id=entity_id or inferred_id,
        metadata_json=safe_metadata,
    )


def record_audit_event(
    db: Session,
    *,
    event_type: str,
    outcome: str,
    shop_id: str | None,
    actor_user_id: str | None,
    metadata: dict[str, Any] | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> None:
    """Add an audit row to the caller's transaction (no commit)."""
    db.add(
        _build_event(
            event_type=event_type,
            outcome=outcome,
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata=metadata,
            entity_type=entity_type,
            entity_id=entity_id,
        )
    )


def record_failed_audit_event(
    *,
    event_type: str,
    outcome: str,
    shop_id: str | None,
    actor_user_id: str | None,
    metadata: dict[str, Any] | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> None:
    """Persist a failed/denied attempt without depending on the request session.

    Audit persistence must never mask the original error, so write failures are
    logged and swallowed.
    """
    event = _build_event(
        event_type=event_type,
        outcome=outcome,
        shop_id=shop_id,
        actor_user_id=actor_user_id,
        metadata=metadata,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    try:
        with SessionLocal() as db:
            db.add(event)
            db.commit()
    except Exception:
        audit_logger.exception("Failed to persist audit event %s", event_type)
