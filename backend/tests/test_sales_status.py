from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.stock_entry import StockEntry

from helpers import verified_signup


def _create_product(client: TestClient, *, sku: str, stock: int = 10) -> str:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Product {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": 1500,
            "stock_quantity": stock,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_order(client: TestClient, product_id: str, *, quantity: int = 3, status_value: str = "paid") -> dict:
    response = client.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": "Status Check",
            "status": status_value,
            "payment_method": "cash",
            "items": [{"product_id": product_id, "quantity": quantity}],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _stock(client: TestClient, product_id: str) -> int:
    items = client.get("/api/v1/inventory/items?limit=100").json()["items"]
    return next(item["stock_quantity"] for item in items if item["id"] == product_id)


def _ledger_for(order_id: str) -> list[tuple[int, str]]:
    with SessionLocal() as db:
        rows = db.execute(
            select(StockEntry.delta, StockEntry.reason).where(
                StockEntry.reference_id == order_id
            )
        ).all()
    return [(int(delta), str(reason)) for delta, reason in rows]


def test_pending_order_can_be_marked_paid_without_stock_change(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-paid",
        email="owner@status-paid.com",
    )
    product_id = _create_product(client, sku="STAT-001")
    order = _create_order(client, product_id, status_value="pending")
    assert _stock(client, product_id) == 7

    response = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "paid"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "paid"
    assert _stock(client, product_id) == 7
    assert _ledger_for(order["id"]) == [(-3, "sale")]


def test_cancel_restores_stock_exactly_once(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-cancel",
        email="owner@status-cancel.com",
    )
    product_id = _create_product(client, sku="STAT-002")
    order = _create_order(client, product_id)

    first_cancel = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "cancelled"}
    )
    second_cancel = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "cancelled"}
    )

    assert first_cancel.status_code == 200
    assert second_cancel.status_code == 200
    assert first_cancel.json()["status"] == "cancelled"
    assert _stock(client, product_id) == 10
    assert _ledger_for(order["id"]) == [(-3, "sale"), (3, "order_cancel")]


def test_pending_order_cancel_restores_stock(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-pending-cancel",
        email="owner@status-pending-cancel.com",
    )
    product_id = _create_product(client, sku="STAT-003")
    order = _create_order(client, product_id, status_value="pending")

    response = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "cancelled"}
    )

    assert response.status_code == 200
    assert _stock(client, product_id) == 10


def test_cancelled_order_cannot_reopen(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-terminal",
        email="owner@status-terminal.com",
    )
    product_id = _create_product(client, sku="STAT-004")
    order = _create_order(client, product_id)
    client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "cancelled"}
    )

    response = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "paid"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Cannot move an order from cancelled to paid"


def test_unknown_status_value_is_rejected(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-invalid",
        email="owner@status-invalid.com",
    )
    product_id = _create_product(client, sku="STAT-005")
    order = _create_order(client, product_id)

    response = client.patch(
        f"/api/v1/sales/orders/{order['id']}/status", json={"status": "refunded"}
    )

    assert response.status_code == 422


def test_missing_or_foreign_order_is_not_found(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-tenant-a",
        email="owner@status-tenant-a.com",
    )
    product_id = _create_product(client, sku="STAT-006")
    foreign_order = _create_order(client, product_id)

    from app.main import app

    with TestClient(app) as other_client:
        verified_signup(
            other_client,
            password="StatusPass123",
            shop_slug="status-tenant-b",
            email="owner@status-tenant-b.com",
        )
        foreign_response = other_client.patch(
            f"/api/v1/sales/orders/{foreign_order['id']}/status",
            json={"status": "cancelled"},
        )
        missing_response = other_client.patch(
            "/api/v1/sales/orders/does-not-exist/status",
            json={"status": "cancelled"},
        )

    assert foreign_response.status_code == 404
    assert missing_response.status_code == 404


def test_concurrent_cancels_restore_stock_once(client: TestClient) -> None:
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-race",
        email="owner@status-race.com",
    )
    product_id = _create_product(client, sku="STAT-007")
    order = _create_order(client, product_id)

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(
            executor.map(
                lambda _: client.patch(
                    f"/api/v1/sales/orders/{order['id']}/status",
                    json={"status": "cancelled"},
                ),
                range(2),
            )
        )

    assert [response.status_code for response in responses] == [200, 200]
    assert _stock(client, product_id) == 10
    assert _ledger_for(order["id"]) == [(-3, "sale"), (3, "order_cancel")]


def test_no_restore_rows_without_items(client: TestClient) -> None:
    # Orders created before line items existed have no rows to restore.
    verified_signup(
        client,
        password="StatusPass123",
        shop_slug="status-legacy",
        email="owner@status-legacy.com",
    )

    dummy_response = client.post(
        "/api/v1/sales/orders/dummy-data", json={"count": 1}
    )
    assert dummy_response.status_code == 201

    orders = client.get("/api/v1/sales/orders").json()["items"]
    legacy_order = orders[0]
    response = client.patch(
        f"/api/v1/sales/orders/{legacy_order['id']}/status",
        json={"status": "cancelled"},
    )

    assert response.status_code == 200
    assert _ledger_for(legacy_order["id"]) == []
    with SessionLocal() as db:
        total = db.scalar(
            select(func.count()).select_from(StockEntry)
        )
    assert total == 0
