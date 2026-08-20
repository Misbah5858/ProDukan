#!/usr/bin/env python3
"""Seed a realistic ProDukan dataset for the load test.

Usage:
  python scripts/seed_perf_data.py --shop-slug demo-store-25064 --orders 5000 --items 2000
  python scripts/seed_perf_data.py --shop-slug demo-store-25064 --clean

The script refuses to run when APP_ENV=production. Seeded rows are tagged with
`LOAD-` prefixes and can be removed with --clean.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import engine  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shop-slug", required=True)
    parser.add_argument("--orders", type=int, default=5000)
    parser.add_argument("--items", type=int, default=2000)
    parser.add_argument("--clean", action="store_true")
    args = parser.parse_args()

    if settings.app_env == "production":
        print("refusing to seed a production database", file=sys.stderr)
        return 1

    with engine.begin() as connection:
        shop_id = connection.execute(
            text("SELECT id FROM shops WHERE slug = :slug"), {"slug": args.shop_slug}
        ).scalar()
        if shop_id is None:
            print(f"shop not found: {args.shop_slug}", file=sys.stderr)
            return 1

        connection.execute(
            text("DELETE FROM sales_order_items WHERE id LIKE 'load-line-%'")
        )
        connection.execute(text("DELETE FROM sales_orders WHERE id LIKE 'load-order-%'"))
        connection.execute(
            text("DELETE FROM inventory_items WHERE sku LIKE 'LOAD-%'")
        )
        if args.clean:
            print("removed seeded rows")
            return 0

        product_id = connection.execute(
            text(
                "SELECT id FROM inventory_items WHERE shop_id = :shop "
                "AND sku NOT LIKE 'LOAD-%' LIMIT 1"
            ),
            {"shop": shop_id},
        ).scalar()
        if product_id is None:
            print("create at least one normal product before seeding", file=sys.stderr)
            return 1

        connection.execute(
            text(
                """
                INSERT INTO inventory_items (
                    id, shop_id, name, sku, category, unit_price_paisa,
                    stock_quantity, reorder_level, is_active, created_at, updated_at
                )
                SELECT 'load-item-' || i, :shop, 'Load Item ' || i,
                       'LOAD-' || i, 'Load Test', 15000, 100, 10, true,
                       now() - (i % 30) * interval '1 day', now()
                FROM generate_series(1, :items) AS i
                """
            ),
            {"shop": shop_id, "items": args.items},
        )
        connection.execute(
            text(
                """
                INSERT INTO sales_orders (
                    id, shop_id, order_code, customer_name, status,
                    payment_method, total_amount_paisa, created_at, updated_at
                )
                SELECT 'load-order-' || i, :shop, 'LOAD-ORD-' || i,
                       'Load Customer', CASE WHEN i % 10 = 0 THEN 'pending' ELSE 'paid' END,
                       'cash', 15000, now() - (i % 30) * interval '1 day', now()
                FROM generate_series(1, :orders) AS i
                """
            ),
            {"shop": shop_id, "orders": args.orders},
        )
        connection.execute(
            text(
                """
                INSERT INTO sales_order_items (
                    id, shop_id, order_id, product_id, product_name, product_sku,
                    quantity, unit_price_paisa, line_total_paisa, created_at
                )
                SELECT 'load-line-' || i, :shop, 'load-order-' || i, :product,
                       'Load Product', 'LOAD-BASE', 1, 15000, 15000,
                       now() - (i % 30) * interval '1 day'
                FROM generate_series(1, :orders) AS i
                """
            ),
            {"shop": shop_id, "orders": args.orders, "product": product_id},
        )
        connection.execute(text("ANALYZE sales_orders"))
        connection.execute(text("ANALYZE sales_order_items"))
        connection.execute(text("ANALYZE inventory_items"))

    print(f"seeded {args.orders} orders and {args.items} inventory items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
