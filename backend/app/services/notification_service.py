from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.notification import Notification
from app.repositories.auth_repository import get_shop_owner_email
from app.services import notification_templates


MAX_ATTEMPTS = 3
RETRY_DELAYS_SECONDS = (1, 5)


class NotificationDeliveryError(Exception):
    pass


def send_email(*, recipient_email: str, subject: str, html: str) -> str | None:
    """Send through Resend and return the provider message id."""
    if not settings.resend_api_key:
        raise NotificationDeliveryError("Email provider is not configured")

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": settings.resend_from_email,
                "to": [recipient_email],
                "subject": subject,
                "html": html,
            },
            timeout=10,
        )
    except httpx.HTTPError as error:
        raise NotificationDeliveryError("Unable to reach email provider") from error

    if response.status_code >= 400:
        try:
            message = response.json().get("message", "")
        except ValueError:
            message = ""
        raise NotificationDeliveryError(
            f"Provider rejected the email with status {response.status_code}"
            + (f": {message}" if message else "")
        )

    try:
        payload = response.json()
    except ValueError:
        return None
    provider_id = payload.get("id") if isinstance(payload, dict) else None
    return provider_id if isinstance(provider_id, str) else None


def enqueue_notification(
    db: Session,
    *,
    shop_id: str,
    event_type: str,
    subject: str,
    body: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    dedupe_hours: int = 0,
) -> Notification | None:
    """Add a pending notification to the caller's transaction (no commit)."""
    recipient_email = get_shop_owner_email(db, shop_id=shop_id)
    if not recipient_email:
        return None

    if dedupe_hours and entity_id:
        threshold = datetime.now(UTC) - timedelta(hours=dedupe_hours)
        duplicate = db.scalar(
            select(Notification.id)
            .where(
                Notification.shop_id == shop_id,
                Notification.event_type == event_type,
                Notification.entity_id == entity_id,
                Notification.created_at >= threshold,
            )
            .limit(1)
        )
        if duplicate:
            return None

    notification = Notification(
        shop_id=shop_id,
        recipient_email=recipient_email,
        channel="email",
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        subject=subject,
        body=body,
        status="pending",
    )
    db.add(notification)
    db.flush()
    return notification


def enqueue_low_stock(
    db: Session, *, shop_id: str, item, stock_quantity: int
) -> Notification | None:
    subject, body = notification_templates.low_stock(
        item_name=item.name,
        sku=item.sku,
        stock_quantity=stock_quantity,
        reorder_level=item.reorder_level,
    )
    return enqueue_notification(
        db,
        shop_id=shop_id,
        event_type="inventory.low_stock",
        subject=subject,
        body=body,
        entity_type="inventory_item",
        entity_id=item.id,
        dedupe_hours=24,
    )


def enqueue_payroll_processed(
    db: Session, *, shop_id: str, entry
) -> Notification | None:
    period_label = entry.period_start.strftime("%Y-%m")
    subject, body = notification_templates.payroll_processed(
        employee_name=entry.employee.name,
        role_title=entry.employee.role_title,
        net_salary_paisa=entry.net_salary_paisa,
        period_label=period_label,
    )
    return enqueue_notification(
        db,
        shop_id=shop_id,
        event_type="payroll.processed",
        subject=subject,
        body=body,
        entity_type="payroll_entry",
        entity_id=entry.id,
    )


def enqueue_order_cancelled(
    db: Session, *, shop_id: str, order
) -> Notification | None:
    subject, body = notification_templates.order_cancelled(
        order_code=order.order_code,
        customer_name=order.customer_name,
        total_amount_paisa=order.total_amount_paisa,
    )
    return enqueue_notification(
        db,
        shop_id=shop_id,
        event_type="sales.order_cancelled",
        subject=subject,
        body=body,
        entity_type="sales_order",
        entity_id=order.id,
    )


def deliver_notification(
    notification_id: str, *, retry_delays: tuple[float, ...] = RETRY_DELAYS_SECONDS
) -> None:
    """Background delivery with retry; never raises into the request path."""
    import time

    from app.core.database import SessionLocal

    for attempt in range(MAX_ATTEMPTS):
        with SessionLocal() as db:
            notification = db.get(Notification, notification_id)
            if notification is None or notification.status == "sent":
                return
            notification.attempts += 1
            try:
                provider_id = send_email(
                    recipient_email=notification.recipient_email,
                    subject=notification.subject,
                    html=notification.body,
                )
            except NotificationDeliveryError as error:
                notification.last_error = str(error)[:300]
                if notification.attempts >= MAX_ATTEMPTS:
                    notification.status = "failed"
                db.commit()
            else:
                notification.status = "sent"
                notification.provider_id = provider_id
                notification.sent_at = datetime.now(UTC)
                notification.last_error = None
                db.commit()
                return

        if attempt < len(retry_delays):
            time.sleep(retry_delays[attempt])


def count_notifications(db: Session, *, shop_id: str, **filters) -> int:
    clauses = _notification_filters(shop_id=shop_id, **filters)
    return int(
        db.scalar(select(func.count()).select_from(Notification).where(*clauses)) or 0
    )


def list_notifications(
    db: Session, *, shop_id: str, limit: int, offset: int, **filters
) -> list[Notification]:
    clauses = _notification_filters(shop_id=shop_id, **filters)
    statement = (
        select(Notification)
        .where(*clauses)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())


def _notification_filters(
    *, shop_id: str, event_type: str | None = None, status: str | None = None
) -> list:
    clauses = [Notification.shop_id == shop_id]
    if event_type:
        clauses.append(Notification.event_type == event_type)
    if status:
        clauses.append(Notification.status == status)
    return clauses
