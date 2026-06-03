from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.inventory_item import InventoryItem
from app.models.payroll_entry import PayrollEntry
from app.models.sales_order import SalesOrder
from app.models.sales_order_item import SalesOrderItem


REPORT_MODULES = ("sales", "inventory", "payroll")


def _range_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    start_at = datetime.combine(start, time.min, tzinfo=UTC)
    end_exclusive = datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
    return start_at, end_exclusive


def get_reports_summary(
    db: Session,
    *,
    shop_id: str,
    start: date,
    end: date,
    modules: set[str],
) -> dict[str, int]:
    summary = {
        "total_orders": 0,
        "paid_revenue_paisa": 0,
        "total_products": 0,
        "inventory_value_paisa": 0,
        "low_stock_products": 0,
        "total_staff": 0,
        "paid_payroll_entries": 0,
        "payroll_committed_paisa": 0,
        "payroll_paid_paisa": 0,
    }
    start_at, end_exclusive = _range_bounds(start, end)

    if "sales" in modules:
        paid_sales_case = case(
            (SalesOrder.status == "paid", SalesOrder.total_amount_paisa),
            else_=0,
        )
        sales_statement = select(
            func.count(SalesOrder.id).label("total_orders"),
            func.coalesce(func.sum(paid_sales_case), 0).label("paid_revenue_paisa"),
        ).where(
            SalesOrder.shop_id == shop_id,
            SalesOrder.created_at >= start_at,
            SalesOrder.created_at < end_exclusive,
        )
        sales_row = db.execute(sales_statement).one()
        summary["total_orders"] = int(sales_row.total_orders or 0)
        summary["paid_revenue_paisa"] = int(sales_row.paid_revenue_paisa or 0)

    if "inventory" in modules:
        inventory_value_expr = (
            InventoryItem.unit_price_paisa * InventoryItem.stock_quantity
        )
        low_stock_case = case(
            (InventoryItem.stock_quantity <= InventoryItem.reorder_level, 1),
            else_=0,
        )
        inventory_statement = select(
            func.count(InventoryItem.id).label("total_products"),
            func.coalesce(func.sum(inventory_value_expr), 0).label(
                "inventory_value_paisa"
            ),
            func.coalesce(func.sum(low_stock_case), 0).label("low_stock_products"),
        ).where(InventoryItem.shop_id == shop_id)
        inventory_row = db.execute(inventory_statement).one()
        summary["total_products"] = int(inventory_row.total_products or 0)
        summary["inventory_value_paisa"] = int(
            inventory_row.inventory_value_paisa or 0
        )
        summary["low_stock_products"] = int(inventory_row.low_stock_products or 0)

    if "payroll" in modules:
        paid_payroll_case = case(
            (PayrollEntry.payment_status == "paid", PayrollEntry.net_salary_paisa),
            else_=0,
        )
        paid_entry_case = case(
            (PayrollEntry.payment_status == "paid", 1), else_=0
        )
        payroll_statement = select(
            func.count(func.distinct(PayrollEntry.employee_id)).label("total_staff"),
            func.coalesce(func.sum(paid_entry_case), 0).label(
                "paid_payroll_entries"
            ),
            func.coalesce(func.sum(PayrollEntry.net_salary_paisa), 0).label(
                "payroll_committed_paisa"
            ),
            func.coalesce(func.sum(paid_payroll_case), 0).label(
                "payroll_paid_paisa"
            ),
        ).where(
            PayrollEntry.shop_id == shop_id,
            PayrollEntry.created_at >= start_at,
            PayrollEntry.created_at < end_exclusive,
        )
        payroll_row = db.execute(payroll_statement).one()
        summary["total_staff"] = int(payroll_row.total_staff or 0)
        summary["paid_payroll_entries"] = int(
            payroll_row.paid_payroll_entries or 0
        )
        summary["payroll_committed_paisa"] = int(
            payroll_row.payroll_committed_paisa or 0
        )
        summary["payroll_paid_paisa"] = int(payroll_row.payroll_paid_paisa or 0)

    return summary


def get_daily_performance(
    db: Session,
    *,
    shop_id: str,
    start: date,
    end: date,
    modules: set[str],
) -> list[dict[str, int | str]]:
    tracked_days = [
        start + timedelta(days=offset) for offset in range((end - start).days + 1)
    ]
    points_by_day = {
        tracked_day: {"order_count": 0, "revenue_paisa": 0, "payroll_paid_paisa": 0}
        for tracked_day in tracked_days
    }
    start_at, end_exclusive = _range_bounds(start, end)

    if "sales" in modules:
        day_expression = func.date(SalesOrder.created_at)
        sales_statement = (
            select(
                day_expression.label("day"),
                func.count(SalesOrder.id).label("order_count"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                SalesOrder.status == "paid",
                                SalesOrder.total_amount_paisa,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ).label("revenue_paisa"),
            )
            .where(
                SalesOrder.shop_id == shop_id,
                SalesOrder.created_at >= start_at,
                SalesOrder.created_at < end_exclusive,
            )
            .group_by(day_expression)
        )
        for day, order_count, revenue_paisa in db.execute(sales_statement).all():
            if day in points_by_day:
                points_by_day[day]["order_count"] = int(order_count or 0)
                points_by_day[day]["revenue_paisa"] = int(revenue_paisa or 0)

    if "payroll" in modules:
        day_expression = func.date(PayrollEntry.created_at)
        payroll_statement = (
            select(
                day_expression.label("day"),
                func.coalesce(func.sum(PayrollEntry.net_salary_paisa), 0).label(
                    "payroll_paid_paisa"
                ),
            )
            .where(
                PayrollEntry.shop_id == shop_id,
                PayrollEntry.payment_status == "paid",
                PayrollEntry.created_at >= start_at,
                PayrollEntry.created_at < end_exclusive,
            )
            .group_by(day_expression)
        )
        for day, payroll_paid_paisa in db.execute(payroll_statement).all():
            if day in points_by_day:
                points_by_day[day]["payroll_paid_paisa"] = int(
                    payroll_paid_paisa or 0
                )

    return [
        {
            "day": tracked_day.isoformat(),
            "order_count": int(points_by_day[tracked_day]["order_count"]),
            "revenue_paisa": int(points_by_day[tracked_day]["revenue_paisa"]),
            "payroll_paid_paisa": int(
                points_by_day[tracked_day]["payroll_paid_paisa"]
            ),
        }
        for tracked_day in tracked_days
    ]


def get_top_products(
    db: Session,
    *,
    shop_id: str,
    start: date,
    end: date,
    limit: int = 5,
) -> list[dict[str, int | str]]:
    """Rank products by paid line-item revenue inside the range."""
    start_at, end_exclusive = _range_bounds(start, end)
    statement = (
        select(
            SalesOrderItem.product_id,
            SalesOrderItem.product_name,
            SalesOrderItem.product_sku,
            func.sum(SalesOrderItem.quantity).label("quantity"),
            func.sum(SalesOrderItem.line_total_paisa).label("revenue_paisa"),
        )
        .join(
            SalesOrder,
            (SalesOrder.id == SalesOrderItem.order_id)
            & (SalesOrder.shop_id == SalesOrderItem.shop_id),
        )
        .where(
            SalesOrderItem.shop_id == shop_id,
            SalesOrder.status == "paid",
            SalesOrder.created_at >= start_at,
            SalesOrder.created_at < end_exclusive,
        )
        .group_by(
            SalesOrderItem.product_id,
            SalesOrderItem.product_name,
            SalesOrderItem.product_sku,
        )
        .order_by(
            func.sum(SalesOrderItem.line_total_paisa).desc(),
            func.sum(SalesOrderItem.quantity).desc(),
        )
        .limit(limit)
    )
    return [
        {
            "product_id": row.product_id,
            "product_name": row.product_name,
            "product_sku": row.product_sku,
            "quantity": int(row.quantity or 0),
            "revenue_paisa": int(row.revenue_paisa or 0),
        }
        for row in db.execute(statement).all()
    ]
