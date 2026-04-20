from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, case, desc, func, select, update
from sqlalchemy.orm import Session

from app.models.sales_order import SalesOrder
from app.models.sales_order_item import SalesOrderItem


def create_sales_order(
    db: Session,
    *,
    shop_id: str,
    order_code: str,
    customer_name: str,
    status: str,
    payment_method: str,
    total_amount_paisa: int,
) -> SalesOrder:
    order = SalesOrder(
        shop_id=shop_id,
        order_code=order_code,
        customer_name=customer_name,
        status=status,
        payment_method=payment_method,
        total_amount_paisa=total_amount_paisa,
    )
    db.add(order)
    db.flush()
    return order


def create_sales_order_item(
    db: Session,
    *,
    shop_id: str,
    order_id: str,
    product_id: str,
    product_name: str,
    product_sku: str,
    quantity: int,
    unit_price_paisa: int,
    line_total_paisa: int,
) -> SalesOrderItem:
    item = SalesOrderItem(
        shop_id=shop_id,
        order_id=order_id,
        product_id=product_id,
        product_name=product_name,
        product_sku=product_sku,
        quantity=quantity,
        unit_price_paisa=unit_price_paisa,
        line_total_paisa=line_total_paisa,
    )
    db.add(item)
    db.flush()
    return item


def list_sales_orders(
    db: Session, *, shop_id: str, limit: int, offset: int = 0
) -> list[SalesOrder]:
    statement: Select[tuple[SalesOrder]] = (
        select(SalesOrder)
        .where(SalesOrder.shop_id == shop_id)
        .order_by(desc(SalesOrder.created_at), desc(SalesOrder.id))
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all())


def count_sales_orders(db: Session, *, shop_id: str) -> int:
    return int(
        db.scalar(
            select(func.count())
            .select_from(SalesOrder)
            .where(SalesOrder.shop_id == shop_id)
        )
        or 0
    )


def get_sales_summary(db: Session, *, shop_id: str) -> dict[str, int]:
    paid_case = case((SalesOrder.status == "paid", 1), else_=0)
    pending_case = case((SalesOrder.status == "pending", 1), else_=0)
    cancelled_case = case((SalesOrder.status == "cancelled", 1), else_=0)
    revenue_case = case(
        (SalesOrder.status == "paid", SalesOrder.total_amount_paisa), else_=0
    )

    statement = select(
        func.count(SalesOrder.id).label("total_orders"),
        func.coalesce(func.sum(paid_case), 0).label("paid_orders"),
        func.coalesce(func.sum(pending_case), 0).label("pending_orders"),
        func.coalesce(func.sum(cancelled_case), 0).label("cancelled_orders"),
        func.coalesce(func.sum(revenue_case), 0).label("revenue_paisa"),
    ).where(SalesOrder.shop_id == shop_id)

    row = db.execute(statement).one()
    return {
        "total_orders": int(row.total_orders or 0),
        "paid_orders": int(row.paid_orders or 0),
        "pending_orders": int(row.pending_orders or 0),
        "cancelled_orders": int(row.cancelled_orders or 0),
        "revenue_paisa": int(row.revenue_paisa or 0),
    }


def get_status_breakdown(db: Session, *, shop_id: str) -> list[dict[str, int | str]]:
    statement = (
        select(
            SalesOrder.status.label("status"),
            func.count(SalesOrder.id).label("order_count"),
        )
        .where(SalesOrder.shop_id == shop_id)
        .group_by(SalesOrder.status)
        .order_by(desc(func.count(SalesOrder.id)))
    )
    rows = db.execute(statement).all()

    counted = {str(row.status): int(row.order_count or 0) for row in rows}
    ordered_statuses = ["paid", "pending", "cancelled"]

    return [
        {
            "status": status,
            "order_count": counted.get(status, 0),
        }
        for status in ordered_statuses
    ]


def get_payment_method_breakdown(
    db: Session,
    *,
    shop_id: str,
) -> list[dict[str, int | str]]:
    statement = (
        select(
            SalesOrder.payment_method.label("payment_method"),
            func.count(SalesOrder.id).label("order_count"),
        )
        .where(SalesOrder.shop_id == shop_id)
        .group_by(SalesOrder.payment_method)
        .order_by(desc(func.count(SalesOrder.id)))
    )

    rows = db.execute(statement).all()
    return [
        {
            "payment_method": str(row.payment_method),
            "order_count": int(row.order_count or 0),
        }
        for row in rows
    ]


def get_daily_revenue(
    db: Session,
    *,
    shop_id: str,
    days: int,
) -> list[dict[str, int | str]]:
    today = datetime.now(UTC).date()
    tracked_days = [
        today - timedelta(days=offset) for offset in range(days - 1, -1, -1)
    ]
    revenue_by_day = {tracked_day: 0 for tracked_day in tracked_days}

    start_datetime = datetime.now(UTC) - timedelta(days=days - 1)
    statement = select(
        SalesOrder.created_at,
        SalesOrder.total_amount_paisa,
        SalesOrder.status,
    ).where(
        SalesOrder.shop_id == shop_id,
        SalesOrder.created_at >= start_datetime,
    )

    for created_at, total_amount_paisa, status in db.execute(statement).all():
        if created_at is None or status != "paid":
            continue

        day = created_at.date()
        if day in revenue_by_day:
            revenue_by_day[day] += int(total_amount_paisa or 0)

    return [
        {
            "day": tracked_day.strftime("%a"),
            "revenue_paisa": revenue_by_day[tracked_day],
        }
        for tracked_day in tracked_days
    ]


def create_dummy_sales_orders(db: Session, *, shop_id: str, count: int) -> int:
    now = datetime.now(UTC)
    statuses = ["paid", "pending", "cancelled", "paid", "paid", "pending"]
    payment_methods = ["cash", "card", "wallet", "bank_transfer"]
    customer_names = [
        "Walk-in Customer",
        "Ayesha Khan",
        "Ali Raza",
        "Fatima Noor",
        "Umer Siddiqui",
    ]

    for index in range(count):
        created_at = now - timedelta(days=index % 7, hours=(index % 5) * 2)
        order = SalesOrder(
            shop_id=shop_id,
            order_code=f"DUMMY-{now.strftime('%m%d%H%M%S')}-{index + 1:03d}",
            customer_name=customer_names[index % len(customer_names)],
            status=statuses[index % len(statuses)],
            payment_method=payment_methods[index % len(payment_methods)],
            total_amount_paisa=12000 + ((index * 1750) % 95000),
            created_at=created_at,
            updated_at=created_at,
        )
        db.add(order)

    db.flush()
    return count


def get_sales_order_by_id(
    db: Session, *, shop_id: str, order_id: str
) -> SalesOrder | None:
    statement = select(SalesOrder).where(
        SalesOrder.id == order_id, SalesOrder.shop_id == shop_id
    )
    return db.scalar(statement)


def transition_sales_order_status(
    db: Session,
    *,
    shop_id: str,
    order_id: str,
    from_status: str,
    to_status: str,
) -> bool:
    """Atomically move an order status; False when the old status no longer matches."""
    result = db.execute(
        update(SalesOrder)
        .where(
            SalesOrder.id == order_id,
            SalesOrder.shop_id == shop_id,
            SalesOrder.status == from_status,
        )
        .values(status=to_status)
    )
    return result.rowcount == 1
