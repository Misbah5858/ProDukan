from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.sales_order import SalesOrder
from app.models.sales_order_item import SalesOrderItem
from app.models.stock_entry import StockEntry

from helpers import verified_signup


def _create_product(
    client: TestClient,
    *,
    sku: str,
    price: int,
    stock: int,
    active: bool = True,
) -> str:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Product {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": price,
            "stock_quantity": stock,
            "reorder_level": 1,
            "is_active": active,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _stock_level(client: TestClient, product_id: str) -> int:
    items = client.get("/api/v1/inventory/items?limit=100").json()["items"]
    return next(item["stock_quantity"] for item in items if item["id"] == product_id)


def _counts() -> tuple[int, int, int]:
    with SessionLocal() as db:
        orders = db.scalar(select(func.count()).select_from(SalesOrder)) or 0
        lines = db.scalar(select(func.count()).select_from(SalesOrderItem)) or 0
        entries = db.scalar(select(func.count()).select_from(StockEntry)) or 0
    return orders, lines, entries


def _post_order(client: TestClient, items: list[dict], **overrides):
    payload = {
        "customer_name": "Integrity Check",
        "status": "paid",
        "payment_method": "cash",
        "items": items,
        **overrides,
    }
    return client.post("/api/v1/sales/orders", json=payload)


def test_multiple_items_compute_totals_and_snapshot_prices(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-integrity",
        email="owner@sales-integrity.com",
    )
    first = _create_product(client, sku="INT-001", price=2500, stock=10)
    second = _create_product(client, sku="INT-002", price=1200, stock=4)

    response = _post_order(
        client,
        [
            {"product_id": first, "quantity": 3},
            {"product_id": second, "quantity": 2},
        ],
        total_amount_paisa=1,
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["total_amount_paisa"] == 9900
    assert [line["line_total_paisa"] for line in body["items"]] == [7500, 2400]
    assert [line["unit_price_paisa"] for line in body["items"]] == [2500, 1200]
    assert _stock_level(client, first) == 7
    assert _stock_level(client, second) == 2
    assert _counts() == (1, 2, 2)

    with SessionLocal() as db:
        reasons = db.scalars(
            select(StockEntry.reason).where(StockEntry.reason == "sale")
        ).all()
    assert reasons == ["sale", "sale"]


def test_insufficient_stock_rolls_back_everything(client: TestClient) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-short",
        email="owner@sales-short.com",
    )
    plenty = _create_product(client, sku="SHORT-001", price=1000, stock=10)
    scarce = _create_product(client, sku="SHORT-002", price=1000, stock=1)

    response = _post_order(
        client,
        [
            {"product_id": plenty, "quantity": 2},
            {"product_id": scarce, "quantity": 5},
        ],
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient stock for Product SHORT-002"
    assert _counts() == (0, 0, 0)
    assert _stock_level(client, plenty) == 10
    assert _stock_level(client, scarce) == 1


def test_inactive_product_is_rejected(client: TestClient) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-inactive",
        email="owner@sales-inactive.com",
    )
    inactive = _create_product(
        client, sku="INACTIVE-001", price=1000, stock=5, active=False
    )

    response = _post_order(client, [{"product_id": inactive, "quantity": 1}])

    assert response.status_code == 409
    assert response.json()["detail"] == "One or more products are unavailable"
    assert _counts() == (0, 0, 0)


def test_cross_tenant_product_is_rejected_without_leaking(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-owner-a",
        email="owner@sales-owner-a.com",
    )
    foreign_product = _create_product(
        client, sku="OWNER-A-001", price=1000, stock=5
    )

    from app.main import app

    with TestClient(app) as other_client:
        verified_signup(
            other_client,
            password="SalesPass123",
            shop_slug="sales-owner-b",
            email="owner@sales-owner-b.com",
        )
        response = _post_order(
            other_client, [{"product_id": foreign_product, "quantity": 1}]
        )

    assert response.status_code == 409
    assert response.json()["detail"] == "One or more products are unavailable"


def test_duplicate_products_and_empty_items_are_rejected(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-validation",
        email="owner@sales-validation.com",
    )
    product = _create_product(client, sku="VALID-001", price=1000, stock=5)

    duplicate = _post_order(
        client,
        [
            {"product_id": product, "quantity": 1},
            {"product_id": product, "quantity": 2},
        ],
    )
    empty = _post_order(client, [])
    zero = _post_order(client, [{"product_id": product, "quantity": 0}])

    assert duplicate.status_code == 422
    assert empty.status_code == 422
    assert zero.status_code == 422
    assert _counts() == (0, 0, 0)


def test_order_code_is_generated_and_duplicates_conflict(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-code",
        email="owner@sales-code.com",
    )
    product = _create_product(client, sku="CODE-001", price=1000, stock=5)

    generated = _post_order(client, [{"product_id": product, "quantity": 1}])
    assert generated.status_code == 201
    assert generated.json()["order_code"].startswith("ORD-")

    first = _post_order(
        client, [{"product_id": product, "quantity": 1}], order_code="FIXED-001"
    )
    second = _post_order(
        client, [{"product_id": product, "quantity": 1}], order_code="FIXED-001"
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["detail"] == "Order code already exists for this shop"


def test_concurrent_orders_cannot_oversell_the_last_unit(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="SalesPass123",
        shop_slug="sales-race",
        email="owner@sales-race.com",
    )
    product = _create_product(client, sku="RACE-001", price=1000, stock=1)

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(
            executor.map(
                lambda _: _post_order(
                    client, [{"product_id": product, "quantity": 1}]
                ),
                range(2),
            )
        )

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [201, 409]
    assert _stock_level(client, product) == 0
    assert _counts() == (1, 1, 1)
