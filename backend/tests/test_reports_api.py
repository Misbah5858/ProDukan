from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup



def inventory_payload(*, sku: str, price_paisa: int, stock: int, reorder: int) -> dict:
    return {
        "name": f"Item {sku}",
        "sku": sku,
        "category": "Essentials",
        "unit_price_paisa": price_paisa,
        "stock_quantity": stock,
        "reorder_level": reorder,
        "is_active": True,
    }


def sales_payload(*, code: str, status: str, items: list[dict]) -> dict:
    return {
        "order_code": code,
        "customer_name": "Walk-in Customer",
        "status": status,
        "payment_method": "cash",
        "items": items,
    }


def sale_product(client: TestClient, *, sku: str, price_paisa: int) -> str:
    response = client.post(
        "/api/v1/inventory/items",
        json=inventory_payload(sku=sku, price_paisa=price_paisa, stock=10, reorder=1),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def payroll_payload(
    *,
    employee_id: str,
    status: str,
    gross: int,
    bonus: int,
    deductions: int,
) -> dict:
    return {
        "employee_id": employee_id,
        "period_start": "2026-04-01",
        "period_end": "2026-04-30",
        "payment_status": status,
        "payment_method": "bank_transfer",
        "gross_salary_paisa": gross,
        "bonus_paisa": bonus,
        "deductions_paisa": deductions,
    }


def payroll_employee(client: TestClient, *, name: str) -> str:
    response = client.post(
        "/api/v1/payroll/employees",
        json={"name": name, "role_title": "Associate"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_reports_overview_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/reports/overview")

    assert response.status_code == 401
    assert response.json()["detail"] == "Unauthorized"


def test_reports_overview_aggregates_module_data(client: TestClient) -> None:
    verified_signup(client, password="ReportsPass123", shop_slug="reports-alpha", email="owner@reports-alpha.com")

    first_inventory = client.post(
        "/api/v1/inventory/items",
        json=inventory_payload(
            sku="REP-INV-1",
            price_paisa=10000,
            stock=5,
            reorder=2,
        ),
    )
    second_inventory = client.post(
        "/api/v1/inventory/items",
        json=inventory_payload(
            sku="REP-INV-2",
            price_paisa=5000,
            stock=1,
            reorder=2,
        ),
    )

    paid_product = sale_product(client, sku="REP-SALE-1", price_paisa=10000)
    pending_product = sale_product(client, sku="REP-SALE-2", price_paisa=12000)

    paid_order = client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="REP-ORD-1",
            status="paid",
            items=[{"product_id": paid_product, "quantity": 3}],
        ),
    )
    pending_order = client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="REP-ORD-2",
            status="pending",
            items=[{"product_id": pending_product, "quantity": 1}],
        ),
    )

    first_employee = payroll_employee(client, name="Report Employee One")
    second_employee = payroll_employee(client, name="Report Employee Two")

    paid_payroll = client.post(
        "/api/v1/payroll/entries",
        json=payroll_payload(
            employee_id=first_employee,
            status="paid",
            gross=200000,
            bonus=10000,
            deductions=5000,
        ),
    )
    scheduled_payroll = client.post(
        "/api/v1/payroll/entries",
        json=payroll_payload(
            employee_id=second_employee,
            status="scheduled",
            gross=150000,
            bonus=0,
            deductions=0,
        ),
    )

    assert first_inventory.status_code == 201
    assert second_inventory.status_code == 201
    assert paid_order.status_code == 201
    assert pending_order.status_code == 201
    assert paid_payroll.status_code == 201
    assert scheduled_payroll.status_code == 201

    report_response = client.get("/api/v1/reports/overview?period_days=14")
    assert report_response.status_code == 200

    payload = report_response.json()
    assert payload["period_days"] == 14

    summary = payload["summary"]
    assert summary["total_orders"] == 2
    assert summary["paid_revenue_paisa"] == 30000
    # 5x10000 + 1x5000 stock items, plus sale stock after orders:
    # 7x10000 + 9x12000
    assert summary["inventory_value_paisa"] == 233000
    assert summary["low_stock_products"] == 1
    assert summary["payroll_committed_paisa"] == 355000
    assert summary["payroll_paid_paisa"] == 205000

    assert len(payload["module_distribution"]) == 3
    assert len(payload["daily_performance"]) == 14


def test_reports_data_is_scoped_per_tenant() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="ReportsPass123", shop_slug="reports-a", email="owner@reports-a.com")

        product_a = sale_product(client_a, sku="A-SALE", price_paisa=11111)
        order_a = client_a.post(
            "/api/v1/sales/orders",
            json=sales_payload(
                code="A-ORDER",
                status="paid",
                items=[{"product_id": product_a, "quantity": 1}],
            ),
        )
        assert order_a.status_code == 201

    with TestClient(app) as client_b:
        verified_signup(client_b, password="ReportsPass123", shop_slug="reports-b", email="owner@reports-b.com")

        product_b = sale_product(client_b, sku="B-SALE", price_paisa=22222)
        order_b = client_b.post(
            "/api/v1/sales/orders",
            json=sales_payload(
                code="B-ORDER",
                status="paid",
                items=[{"product_id": product_b, "quantity": 1}],
            ),
        )
        assert order_b.status_code == 201

        report_b = client_b.get("/api/v1/reports/overview")
        assert report_b.status_code == 200
        assert report_b.json()["summary"]["total_orders"] == 1
        assert report_b.json()["summary"]["paid_revenue_paisa"] == 22222

    with TestClient(app) as client_a_again:
        login_a = client_a_again.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": "reports-a",
                "email": "owner@reports-a.com",
                "password": "ReportsPass123",
            },
        )
        assert login_a.status_code == 200

        report_a = client_a_again.get("/api/v1/reports/overview")
        assert report_a.status_code == 200
        assert report_a.json()["summary"]["total_orders"] == 1
        assert report_a.json()["summary"]["paid_revenue_paisa"] == 11111


def test_custom_range_filters_sales_and_payroll(client: TestClient) -> None:
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import text

    from app.core.database import engine

    verified_signup(
        client,
        password="ReportsPass123",
        shop_slug="reports-range",
        email="owner@reports-range.com",
    )
    product = sale_product(client, sku="RANGE-1", price_paisa=10000)
    order = client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="RANGE-ORDER",
            status="paid",
            items=[{"product_id": product, "quantity": 2}],
        ),
    )
    assert order.status_code == 201
    employee = payroll_employee(client, name="Range Employee")
    entry = client.post(
        "/api/v1/payroll/entries",
        json=payroll_payload(
            employee_id=employee,
            status="paid",
            gross=100000,
            bonus=0,
            deductions=0,
        ),
    )
    assert entry.status_code == 201

    old_day = datetime.now(UTC) - timedelta(days=60)
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE sales_orders SET created_at = :day WHERE shop_id = (SELECT id FROM shops WHERE slug = 'reports-range')"),
            {"day": old_day},
        )
        connection.execute(
            text("UPDATE payroll_entries SET created_at = :day WHERE shop_id = (SELECT id FROM shops WHERE slug = 'reports-range')"),
            {"day": old_day},
        )

    today = datetime.now(UTC).date()
    recent = client.get(
        "/api/v1/reports/overview",
        params={"start": str(today - timedelta(days=7)), "end": str(today)},
    )
    assert recent.status_code == 200
    assert recent.json()["summary"]["total_orders"] == 0
    assert recent.json()["summary"]["payroll_paid_paisa"] == 0
    assert recent.json()["period_days"] == 8

    older_start = (old_day - timedelta(days=1)).date()
    older = client.get(
        "/api/v1/reports/overview",
        params={"start": str(older_start), "end": str(old_day.date())},
    )
    assert older.status_code == 200
    assert older.json()["summary"]["total_orders"] == 1
    assert older.json()["summary"]["paid_revenue_paisa"] == 20000
    assert older.json()["summary"]["payroll_paid_paisa"] == 100000
    assert older.json()["daily_performance"][-1]["day"] == str(old_day.date())


def test_module_filter_limits_kpis_and_distribution(client: TestClient) -> None:
    verified_signup(
        client,
        password="ReportsPass123",
        shop_slug="reports-modules",
        email="owner@reports-modules.com",
    )
    product = sale_product(client, sku="MOD-1", price_paisa=10000)
    order = client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="MOD-ORDER",
            status="paid",
            items=[{"product_id": product, "quantity": 1}],
        ),
    )
    assert order.status_code == 201

    sales_only = client.get("/api/v1/reports/overview?module=sales")
    assert sales_only.status_code == 200
    payload = sales_only.json()
    assert payload["modules"] == ["sales"]
    assert payload["summary"]["total_orders"] == 1
    assert payload["summary"]["inventory_value_paisa"] == 0
    assert payload["summary"]["payroll_committed_paisa"] == 0
    assert [point["module"] for point in payload["module_distribution"]] == ["sales"]
    assert len(payload["top_products"]) == 1

    inventory_only = client.get("/api/v1/reports/overview?module=inventory")
    assert inventory_only.status_code == 200
    payload = inventory_only.json()
    assert payload["summary"]["inventory_value_paisa"] > 0
    assert payload["summary"]["total_orders"] == 0
    assert payload["top_products"] == []


def test_top_products_match_line_item_totals(client: TestClient) -> None:
    from sqlalchemy import func, select

    from app.core.database import SessionLocal
    from app.models.sales_order import SalesOrder
    from app.models.sales_order_item import SalesOrderItem

    verified_signup(
        client,
        password="ReportsPass123",
        shop_slug="reports-top",
        email="owner@reports-top.com",
    )
    expensive = sale_product(client, sku="TOP-1", price_paisa=50000)
    cheap = sale_product(client, sku="TOP-2", price_paisa=10000)

    assert client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="TOP-ORDER-1",
            status="paid",
            items=[
                {"product_id": expensive, "quantity": 1},
                {"product_id": cheap, "quantity": 5},
            ],
        ),
    ).status_code == 201
    assert client.post(
        "/api/v1/sales/orders",
        json=sales_payload(
            code="TOP-ORDER-2",
            status="paid",
            items=[{"product_id": cheap, "quantity": 2}],
        ),
    ).status_code == 201

    payload = client.get("/api/v1/reports/overview").json()
    tops = {row["product_id"]: row for row in payload["top_products"]}

    with SessionLocal() as db:
        rows = db.execute(
            select(
                SalesOrderItem.product_id,
                func.sum(SalesOrderItem.quantity).label("quantity"),
                func.sum(SalesOrderItem.line_total_paisa).label("revenue"),
            )
            .join(SalesOrder, SalesOrder.id == SalesOrderItem.order_id)
            .where(SalesOrder.status == "paid")
            .group_by(SalesOrderItem.product_id)
        ).all()
    expected = {
        row.product_id: {"quantity": int(row.quantity), "revenue_paisa": int(row.revenue)}
        for row in rows
    }

    assert set(tops) == set(expected)
    for product_id, values in expected.items():
        assert tops[product_id]["quantity"] == values["quantity"]
        assert tops[product_id]["revenue_paisa"] == values["revenue_paisa"]
    assert payload["top_products"][0]["product_id"] == cheap
    assert tops[cheap]["revenue_paisa"] == 70000


def test_invalid_report_ranges_and_modules_are_rejected(client: TestClient) -> None:
    verified_signup(
        client,
        password="ReportsPass123",
        shop_slug="reports-invalid",
        email="owner@reports-invalid.com",
    )

    assert client.get("/api/v1/reports/overview?start=2026-05-10").status_code == 422
    assert (
        client.get(
            "/api/v1/reports/overview?start=2026-05-10&end=2026-05-01"
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/api/v1/reports/overview?start=2024-01-01&end=2026-01-01"
        ).status_code
        == 422
    )
    assert (
        client.get("/api/v1/reports/overview?module=bogus").status_code == 422
    )


def test_reports_p95_under_seeded_load(client: TestClient) -> None:
    import time

    from sqlalchemy import text

    from app.core.database import engine

    verified_signup(
        client,
        password="ReportsPass123",
        shop_slug="reports-perf",
        email="owner@reports-perf.com",
    )
    product = sale_product(client, sku="PERF-1", price_paisa=12345)

    with engine.begin() as connection:
        shop_id = connection.execute(
            text("SELECT id FROM shops WHERE slug = 'reports-perf'")
        ).scalar_one()
        connection.execute(
            text(
                """
                INSERT INTO sales_orders (
                    id, shop_id, order_code, customer_name, status,
                    payment_method, total_amount_paisa, created_at
                )
                SELECT 'perf-' || i, :shop_id, 'PERF-' || i, 'Load Customer',
                       'paid', 'cash', 12345, now() - (i % 30) * interval '1 day'
                FROM generate_series(1, 5000) AS i
                """
            ),
            {"shop_id": shop_id},
        )
        connection.execute(
            text(
                """
                INSERT INTO sales_order_items (
                    id, shop_id, order_id, product_id, product_name, product_sku,
                    quantity, unit_price_paisa, line_total_paisa
                )
                SELECT 'perf-line-' || i, :shop_id, 'perf-' || i, :product_id,
                       'Perf Product', 'PERF-1', 1, 12345, 12345
                FROM generate_series(1, 5000) AS i
                """
            ),
            {"shop_id": shop_id, "product_id": product},
        )
        connection.execute(text("ANALYZE sales_orders"))
        connection.execute(text("ANALYZE sales_order_items"))

    durations = []
    for _ in range(20):
        started = time.perf_counter()
        response = client.get("/api/v1/reports/overview?period_days=30")
        durations.append(time.perf_counter() - started)
        assert response.status_code == 200

    durations.sort()
    p95 = durations[int(len(durations) * 0.95) - 1]
    assert response.json()["summary"]["total_orders"] == 5000
    assert p95 < 0.5, f"p95 was {p95 * 1000:.1f}ms"
