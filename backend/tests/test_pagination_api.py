from datetime import date, timedelta

from fastapi.testclient import TestClient

from helpers import verified_signup


def test_inventory_list_paginates_with_total(client: TestClient) -> None:
    verified_signup(
        client,
        password="PagePass123",
        shop_slug="page-inventory",
        email="owner@page-inventory.com",
    )

    for index in range(3):
        response = client.post(
            "/api/v1/inventory/items",
            json={
                "name": f"Item {index}",
                "sku": f"PAGE-{index}",
                "category": "General",
                "unit_price_paisa": 1000,
                "stock_quantity": 5,
                "reorder_level": 1,
                "is_active": True,
            },
        )
        assert response.status_code == 201, response.text

    page = client.get("/api/v1/inventory/items?limit=2&offset=2")

    assert page.status_code == 200
    body = page.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert body["offset"] == 2
    assert len(body["items"]) == 1


def test_sales_orders_paginate_with_total(client: TestClient) -> None:
    verified_signup(
        client,
        password="PagePass123",
        shop_slug="page-sales",
        email="owner@page-sales.com",
    )

    item = client.post(
        "/api/v1/inventory/items",
        json={
            "name": "Paged Product",
            "sku": "PAGED-1",
            "category": "General",
            "unit_price_paisa": 500,
            "stock_quantity": 20,
            "reorder_level": 1,
            "is_active": True,
        },
    ).json()

    for _ in range(3):
        response = client.post(
            "/api/v1/sales/orders",
            json={
                "customer_name": "Paged Customer",
                "status": "paid",
                "payment_method": "cash",
                "items": [{"product_id": item["id"], "quantity": 1}],
            },
        )
        assert response.status_code == 201, response.text

    page = client.get("/api/v1/sales/orders?limit=2&offset=0")

    assert page.status_code == 200
    body = page.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2


def test_payroll_entries_and_history_paginate(client: TestClient) -> None:
    verified_signup(
        client,
        password="PagePass123",
        shop_slug="page-payroll",
        email="owner@page-payroll.com",
    )

    employee = client.post(
        "/api/v1/payroll/employees",
        json={"name": "Paged Employee", "role_title": "Cashier"},
    ).json()

    base = date(2026, 1, 1)
    for index in range(3):
        start = base + timedelta(days=index * 31)
        end = start + timedelta(days=30)
        response = client.post(
            "/api/v1/payroll/entries",
            json={
                "employee_id": employee["id"],
                "period_start": start.isoformat(),
                "period_end": end.isoformat(),
                "payment_status": "scheduled",
                "payment_method": "bank_transfer",
                "gross_salary_paisa": 100_000,
                "bonus_paisa": 0,
                "deductions_paisa": 0,
            },
        )
        assert response.status_code == 201, response.text

    page = client.get("/api/v1/payroll/entries?limit=2&offset=1")
    assert page.status_code == 200
    body = page.json()
    assert body["total"] == 3
    assert body["offset"] == 1
    assert len(body["items"]) == 2

    history = client.get(
        f"/api/v1/payroll/employees/{employee['id']}/history?limit=1&offset=2"
    )
    assert history.status_code == 200
    history_body = history.json()
    assert history_body["total"] == 3
    assert len(history_body["items"]) == 1
