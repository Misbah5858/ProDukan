from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup



def create_product(
    client: TestClient, *, sku: str, unit_price_paisa: int, stock_quantity: int = 100
) -> str:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Product {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": unit_price_paisa,
            "stock_quantity": stock_quantity,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_order_payload(
    *,
    order_code: str | None = None,
    status: str,
    payment_method: str,
    items: list[dict],
) -> dict:
    payload = {
        "customer_name": "Walk-in Customer",
        "status": status,
        "payment_method": payment_method,
        "items": items,
    }
    if order_code is not None:
        payload["order_code"] = order_code
    return payload


def test_sales_overview_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/sales/overview")

    assert response.status_code == 401
    assert response.json()["detail"] == "Unauthorized"


def test_sales_create_and_overview_summary(client: TestClient) -> None:
    verified_signup(client, password="SalesPass123", shop_slug="alpha-sales", email="owner@alpha-sales.com")
    product_id = create_product(
        client, sku="SALE-001", unit_price_paisa=2500, stock_quantity=100
    )

    create_paid = client.post(
        "/api/v1/sales/orders",
        json=create_order_payload(
            order_code="ORD-001",
            status="paid",
            payment_method="cash",
            items=[{"product_id": product_id, "quantity": 4}],
        ),
    )
    create_pending = client.post(
        "/api/v1/sales/orders",
        json=create_order_payload(
            order_code="ORD-002",
            status="pending",
            payment_method="card",
            items=[{"product_id": product_id, "quantity": 2}],
        ),
    )
    create_cancelled = client.post(
        "/api/v1/sales/orders",
        json=create_order_payload(
            order_code="ORD-003",
            status="cancelled",
            payment_method="wallet",
            items=[{"product_id": product_id, "quantity": 1}],
        ),
    )

    assert create_paid.status_code == 201
    assert create_pending.status_code == 201
    assert create_cancelled.status_code == 201
    assert create_paid.json()["total_amount_paisa"] == 10000
    assert create_paid.json()["items"] == [
        {
            "product_id": product_id,
            "product_name": "Product SALE-001",
            "product_sku": "SALE-001",
            "quantity": 4,
            "unit_price_paisa": 2500,
            "line_total_paisa": 10000,
        }
    ]

    overview_response = client.get("/api/v1/sales/overview")
    list_response = client.get("/api/v1/sales/orders")

    assert overview_response.status_code == 200
    assert list_response.status_code == 200

    overview = overview_response.json()
    assert overview["summary"]["total_orders"] == 3
    assert overview["summary"]["paid_orders"] == 1
    assert overview["summary"]["pending_orders"] == 1
    assert overview["summary"]["cancelled_orders"] == 1
    assert overview["summary"]["revenue_paisa"] == 10000
    assert len(list_response.json()["items"]) == 3

    items = client.get("/api/v1/inventory/items").json()["items"]
    assert items[0]["stock_quantity"] == 93
    movements = client.get(
        f"/api/v1/inventory/items/{product_id}/movements"
    ).json()["entries"]
    assert [(entry["delta"], entry["reason"]) for entry in movements] == [
        (-1, "sale"),
        (-2, "sale"),
        (-4, "sale"),
    ]


def test_sales_dummy_data_generation(client: TestClient) -> None:
    verified_signup(client, password="SalesPass123", shop_slug="dummy-sales", email="owner@dummy-sales.com")

    dummy_response = client.post(
        "/api/v1/sales/orders/dummy-data",
        json={"count": 12},
    )
    assert dummy_response.status_code == 201
    assert dummy_response.json()["created_orders"] == 12

    overview_response = client.get("/api/v1/sales/overview")
    assert overview_response.status_code == 200
    assert overview_response.json()["summary"]["total_orders"] == 12


def test_sales_data_is_scoped_per_tenant() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="SalesPass123", shop_slug="sales-a", email="owner@sales-a.com")
        product_a = create_product(client_a, sku="A-100", unit_price_paisa=25000)

        create_a = client_a.post(
            "/api/v1/sales/orders",
            json=create_order_payload(
                order_code="A-100",
                status="paid",
                payment_method="cash",
                items=[{"product_id": product_a, "quantity": 1}],
            ),
        )
        assert create_a.status_code == 201

    with TestClient(app) as client_b:
        verified_signup(client_b, password="SalesPass123", shop_slug="sales-b", email="owner@sales-b.com")
        product_b = create_product(client_b, sku="B-200", unit_price_paisa=30000)

        create_b = client_b.post(
            "/api/v1/sales/orders",
            json=create_order_payload(
                order_code="B-200",
                status="paid",
                payment_method="card",
                items=[{"product_id": product_b, "quantity": 1}],
            ),
        )
        assert create_b.status_code == 201

        overview_b = client_b.get("/api/v1/sales/overview")
        assert overview_b.status_code == 200
        assert overview_b.json()["summary"]["total_orders"] == 1

    with TestClient(app) as client_a_again:
        login_a = client_a_again.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": "sales-a",
                "email": "owner@sales-a.com",
                "password": "SalesPass123",
            },
        )
        assert login_a.status_code == 200

        overview_a = client_a_again.get("/api/v1/sales/overview")
        assert overview_a.status_code == 200
        assert overview_a.json()["summary"]["total_orders"] == 1
        assert overview_a.json()["summary"]["revenue_paisa"] == 25000
