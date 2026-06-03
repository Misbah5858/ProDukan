from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent
from app.models.employee import Employee
from app.models.inventory_item import InventoryItem
from app.models.payroll_entry import PayrollEntry
from app.models.sales_order import SalesOrder


CSV_ROW_LIMIT = 10_000
PDF_ROW_LIMIT = 2_000


def _range_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    start_at = datetime.combine(start, time.min, tzinfo=UTC)
    end_exclusive = datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
    return start_at, end_exclusive


def _fetch(
    db: Session, statement, *, limit: int
) -> tuple[list[Any], bool]:
    rows = list(db.scalars(statement.limit(limit + 1)).all())
    return rows[:limit], len(rows) > limit


def fetch_sales_rows(
    db: Session, *, shop_id: str, start: date, end: date, limit: int
) -> tuple[list[list[str]], bool]:
    start_at, end_exclusive = _range_bounds(start, end)
    statement = (
        select(SalesOrder)
        .where(
            SalesOrder.shop_id == shop_id,
            SalesOrder.created_at >= start_at,
            SalesOrder.created_at < end_exclusive,
        )
        .order_by(SalesOrder.created_at.desc())
    )
    orders, truncated = _fetch(db, statement, limit=limit)
    rows = [
        [
            order.order_code,
            order.created_at.isoformat(),
            order.customer_name,
            order.status,
            order.payment_method,
            str(order.total_amount_paisa),
        ]
        for order in orders
    ]
    return rows, truncated


def fetch_inventory_rows(
    db: Session, *, shop_id: str, limit: int
) -> tuple[list[list[str]], bool]:
    statement = (
        select(InventoryItem)
        .where(InventoryItem.shop_id == shop_id)
        .order_by(InventoryItem.name)
    )
    items, truncated = _fetch(db, statement, limit=limit)
    rows = [
        [
            item.sku,
            item.name,
            item.category,
            str(item.stock_quantity),
            str(item.reorder_level),
            str(item.unit_price_paisa),
            "yes" if item.is_active else "no",
        ]
        for item in items
    ]
    return rows, truncated


def fetch_payroll_rows(
    db: Session, *, shop_id: str, start: date, end: date, limit: int
) -> tuple[list[list[str]], bool]:
    start_at, end_exclusive = _range_bounds(start, end)
    statement = (
        select(PayrollEntry, Employee)
        .join(Employee, Employee.id == PayrollEntry.employee_id)
        .where(
            PayrollEntry.shop_id == shop_id,
            PayrollEntry.created_at >= start_at,
            PayrollEntry.created_at < end_exclusive,
        )
        .order_by(PayrollEntry.created_at.desc())
    )
    records = db.execute(statement.limit(limit + 1)).all()
    truncated = len(records) > limit
    rows = [
        [
            employee.code,
            employee.name,
            entry.period_start.isoformat(),
            entry.period_end.isoformat(),
            entry.payment_status,
            entry.payment_method,
            str(entry.gross_salary_paisa),
            str(entry.bonus_paisa),
            str(entry.deductions_paisa),
            str(entry.net_salary_paisa),
        ]
        for entry, employee in records[:limit]
    ]
    return rows, truncated


def fetch_audit_rows(
    db: Session, *, shop_id: str, start: date, end: date, limit: int
) -> tuple[list[list[str]], bool]:
    import json

    start_at, end_exclusive = _range_bounds(start, end)
    statement = (
        select(AuditEvent)
        .where(
            AuditEvent.shop_id == shop_id,
            AuditEvent.created_at >= start_at,
            AuditEvent.created_at < end_exclusive,
        )
        .order_by(AuditEvent.created_at.desc())
    )
    events, truncated = _fetch(db, statement, limit=limit)
    rows = [
        [
            event.created_at.isoformat(),
            event.event_type,
            event.outcome,
            event.actor_user_id or "",
            event.entity_type or "",
            event.entity_id or "",
            json.dumps(event.metadata_json, separators=(",", ":")),
        ]
        for event in events
    ]
    return rows, truncated
