from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import Select, asc, desc, func, or_, select, update
from sqlalchemy.orm import Session

from app.models.inventory_item import InventoryItem
from app.models.stock_entry import StockEntry


def create_inventory_item(
    db: Session,
    *,
    shop_id: str,
    name: str,
    sku: str,
    category: str,
    unit_price_paisa: int,
    stock_quantity: int,
    reorder_level: int,
    is_active: bool,
) -> InventoryItem:
    item = InventoryItem(
        shop_id=shop_id,
        name=name,
        sku=sku,
        category=category,
        unit_price_paisa=unit_price_paisa,
        stock_quantity=stock_quantity,
        reorder_level=reorder_level,
        is_active=is_active,
    )
    db.add(item)
    db.flush()
    return item


def create_dummy_inventory_items(
    db: Session,
    *,
    shop_id: str,
    count: int,
) -> int:
    product_names = [
        "Rice Pack",
        "Sugar Bag",
        "Tea Box",
        "Cooking Oil",
        "Biscuits",
        "Soap Bar",
        "Milk Pack",
        "Spice Mix",
    ]
    categories = ["Grocery", "Household", "Beverage", "Snacks"]

    for index in range(count):
        sku_seed = uuid4().hex[:8].upper()
        item = InventoryItem(
            shop_id=shop_id,
            name=f"{product_names[index % len(product_names)]} {index + 1}",
            sku=f"DUM-{sku_seed}-{index + 1:03d}",
            category=categories[index % len(categories)],
            unit_price_paisa=5500 + ((index * 1700) % 38000),
            stock_quantity=6 + ((index * 3) % 35),
            reorder_level=2 + (index % 6),
            is_active=True,
        )
        db.add(item)

    db.flush()
    return count


SORT_ORDERS = {
    "created_at": (asc(InventoryItem.created_at),),
    "-created_at": (desc(InventoryItem.created_at),),
    "updated_at": (asc(InventoryItem.updated_at),),
    "-updated_at": (desc(InventoryItem.updated_at),),
    "name": (asc(func.lower(InventoryItem.name)),),
    "-name": (desc(func.lower(InventoryItem.name)),),
    "stock_quantity": (asc(InventoryItem.stock_quantity),),
    "-stock_quantity": (desc(InventoryItem.stock_quantity),),
    "unit_price_paisa": (asc(InventoryItem.unit_price_paisa),),
    "-unit_price_paisa": (desc(InventoryItem.unit_price_paisa),),
}
DEFAULT_SORT = "-updated_at"


def _filtered_items_statement(
    *,
    shop_id: str,
    query: str | None,
    category: str | None,
    status: str | None,
) -> Select[tuple[InventoryItem]]:
    statement: Select[tuple[InventoryItem]] = select(InventoryItem).where(
        InventoryItem.shop_id == shop_id
    )
    if query:
        escaped = (
            query.strip().lower()
            .replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        pattern = f"%{escaped}%"
        statement = statement.where(
            or_(
                InventoryItem.name.ilike(pattern, escape="\\"),
                InventoryItem.sku.ilike(pattern, escape="\\"),
                InventoryItem.category.ilike(pattern, escape="\\"),
            )
        )
    if category:
        statement = statement.where(InventoryItem.category == category)
    if status == "active":
        statement = statement.where(InventoryItem.is_active.is_(True))
    elif status == "inactive":
        statement = statement.where(InventoryItem.is_active.is_(False))
    return statement


def list_inventory_items(
    db: Session,
    *,
    shop_id: str,
    limit: int,
    offset: int = 0,
    query: str | None = None,
    category: str | None = None,
    status: str | None = None,
    sort: str = DEFAULT_SORT,
) -> list[InventoryItem]:
    statement = _filtered_items_statement(
        shop_id=shop_id, query=query, category=category, status=status
    )
    statement = (
        statement.order_by(*SORT_ORDERS.get(sort, SORT_ORDERS[DEFAULT_SORT]), InventoryItem.id)
        .offset(offset)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def count_inventory_items(
    db: Session,
    *,
    shop_id: str,
    query: str | None = None,
    category: str | None = None,
    status: str | None = None,
) -> int:
    statement = _filtered_items_statement(
        shop_id=shop_id, query=query, category=category, status=status
    )
    count_statement = select(func.count()).select_from(statement.subquery())
    return db.scalar(count_statement) or 0


def get_inventory_item_by_id(
    db: Session,
    *,
    shop_id: str,
    item_id: str,
) -> InventoryItem | None:
    statement: Select[tuple[InventoryItem]] = select(InventoryItem).where(
        InventoryItem.shop_id == shop_id,
        InventoryItem.id == item_id,
    )
    return db.scalar(statement)


def get_inventory_summary(db: Session, *, shop_id: str) -> dict[str, int]:
    total_products = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(InventoryItem.shop_id == shop_id)
    )
    active_products = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(InventoryItem.shop_id == shop_id, InventoryItem.is_active.is_(True))
    )
    low_stock_products = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(
            InventoryItem.shop_id == shop_id,
            InventoryItem.stock_quantity <= InventoryItem.reorder_level,
        )
    )

    inventory_value_paisa_expr = (
        InventoryItem.unit_price_paisa * InventoryItem.stock_quantity
    )
    inventory_value_paisa = db.scalar(
        select(func.coalesce(func.sum(inventory_value_paisa_expr), 0)).where(
            InventoryItem.shop_id == shop_id
        )
    )

    return {
        "total_products": int(total_products or 0),
        "active_products": int(active_products or 0),
        "low_stock_products": int(low_stock_products or 0),
        "inventory_value_paisa": int(inventory_value_paisa or 0),
    }


def get_category_breakdown(
    db: Session,
    *,
    shop_id: str,
    limit: int,
) -> list[dict[str, int | str]]:
    category_expr = func.coalesce(InventoryItem.category, "General")
    inventory_value_paisa_expr = (
        InventoryItem.unit_price_paisa * InventoryItem.stock_quantity
    )
    product_count_expr = func.count(InventoryItem.id)
    value_sum_expr = func.coalesce(func.sum(inventory_value_paisa_expr), 0)

    statement = (
        select(
            category_expr.label("category"),
            product_count_expr.label("product_count"),
            value_sum_expr.label("inventory_value_paisa"),
        )
        .where(InventoryItem.shop_id == shop_id)
        .group_by(category_expr)
        .order_by(desc(product_count_expr), desc(value_sum_expr))
        .limit(limit)
    )

    rows = db.execute(statement).all()
    return [
        {
            "category": str(row.category),
            "product_count": int(row.product_count or 0),
            "inventory_value_paisa": int(row.inventory_value_paisa or 0),
        }
        for row in rows
    ]


def get_stock_level_buckets(db: Session, *, shop_id: str) -> list[dict[str, int | str]]:
    out_of_stock = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(InventoryItem.shop_id == shop_id, InventoryItem.stock_quantity <= 0)
    )
    low_stock = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(
            InventoryItem.shop_id == shop_id,
            InventoryItem.stock_quantity > 0,
            InventoryItem.stock_quantity <= InventoryItem.reorder_level,
        )
    )
    healthy = db.scalar(
        select(func.count())
        .select_from(InventoryItem)
        .where(
            InventoryItem.shop_id == shop_id,
            InventoryItem.stock_quantity > InventoryItem.reorder_level,
        )
    )

    return [
        {"label": "Out of stock", "product_count": int(out_of_stock or 0)},
        {"label": "Low stock", "product_count": int(low_stock or 0)},
        {"label": "Healthy stock", "product_count": int(healthy or 0)},
    ]


def get_recent_activity(
    db: Session,
    *,
    shop_id: str,
    days: int,
) -> list[dict[str, int | str]]:
    today = datetime.now(UTC).date()
    tracked_days = [
        today - timedelta(days=offset) for offset in range(days - 1, -1, -1)
    ]
    counts_by_day = {tracked_day: 0 for tracked_day in tracked_days}

    start_datetime = datetime.now(UTC) - timedelta(days=days - 1)
    statement = select(InventoryItem.created_at).where(
        InventoryItem.shop_id == shop_id,
        InventoryItem.created_at >= start_datetime,
    )

    for created_at in db.scalars(statement).all():
        if created_at is None:
            continue

        item_day = created_at.date()
        if item_day in counts_by_day:
            counts_by_day[item_day] += 1

    return [
        {
            "day": tracked_day.strftime("%a"),
            "items_added": counts_by_day[tracked_day],
        }
        for tracked_day in tracked_days
    ]


def apply_stock_delta(
    db: Session, *, shop_id: str, item_id: str, delta: int
) -> int | None:
    """Atomically apply a stock delta; returns the new level or None."""
    statement = (
        update(InventoryItem)
        .where(
            InventoryItem.id == item_id,
            InventoryItem.shop_id == shop_id,
            InventoryItem.stock_quantity + delta >= 0,
        )
        .values(stock_quantity=InventoryItem.stock_quantity + delta)
        .returning(InventoryItem.stock_quantity)
    )
    return db.execute(statement).scalar_one_or_none()


def create_stock_entry(
    db: Session,
    *,
    shop_id: str,
    item_id: str,
    delta: int,
    reason: str,
    reference_type: str | None,
    reference_id: str | None,
    created_by: str | None,
) -> StockEntry:
    entry = StockEntry(
        shop_id=shop_id,
        item_id=item_id,
        delta=delta,
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
        created_by=created_by,
    )
    db.add(entry)
    db.flush()
    return entry


def list_stock_entries(
    db: Session, *, shop_id: str, item_id: str, limit: int
) -> list[StockEntry]:
    statement = (
        select(StockEntry)
        .where(StockEntry.shop_id == shop_id, StockEntry.item_id == item_id)
        .order_by(desc(StockEntry.created_at))
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def list_active_items_by_ids(
    db: Session, *, shop_id: str, item_ids: list[str]
) -> list[InventoryItem]:
    if not item_ids:
        return []
    statement = select(InventoryItem).where(
        InventoryItem.shop_id == shop_id,
        InventoryItem.id.in_(item_ids),
        InventoryItem.is_active.is_(True),
    )
    return list(db.scalars(statement).all())
