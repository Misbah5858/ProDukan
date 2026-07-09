from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.main import app
from app.models.stock_entry import StockEntry

from helpers import verified_signup


def _create_item(client: TestClient, *, sku: str, stock_quantity: int) -> str:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Product {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": 15000,
            "stock_quantity": stock_quantity,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _ledger_rows() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(StockEntry)) or 0


def _adjust(client: TestClient, item_id: str, delta: int, reason: str = "restock"):
    return client.post(
        f"/api/v1/inventory/items/{item_id}/adjust",
        json={"delta": delta, "reason": reason},
    )


def test_positive_adjustment_updates_stock_and_writes_one_entry(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-positive",
        email="owner@adjust-positive.com",
    )
    item_id = _create_item(client, sku="ADJ-001", stock_quantity=5)

    response = _adjust(client, item_id, 3, "restock")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["item"]["stock_quantity"] == 8
    assert body["entry"]["delta"] == 3
    assert body["entry"]["reason"] == "restock"
    assert body["entry"]["created_by"]
    assert _ledger_rows() == 1


def test_negative_adjustment_updates_stock_and_writes_one_entry(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-negative",
        email="owner@adjust-negative.com",
    )
    item_id = _create_item(client, sku="ADJ-002", stock_quantity=5)

    response = _adjust(client, item_id, -2, "sale")

    assert response.status_code == 200, response.text
    assert response.json()["item"]["stock_quantity"] == 3
    assert _ledger_rows() == 1


def test_insufficient_stock_returns_conflict_and_writes_nothing(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-conflict",
        email="owner@adjust-conflict.com",
    )
    item_id = _create_item(client, sku="ADJ-003", stock_quantity=2)

    response = _adjust(client, item_id, -3, "sale")

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient stock for this adjustment"


    items = client.get("/api/v1/inventory/items").json()["items"]
    assert [item["stock_quantity"] for item in items] == [2]
    assert _ledger_rows() == 0


def test_cross_tenant_item_returns_not_found(client: TestClient) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-tenant-a",
        email="owner@adjust-tenant-a.com",
    )
    foreign_item_id = _create_item(client, sku="ADJ-004", stock_quantity=4)

    with TestClient(app) as other_client:
        verified_signup(
            other_client,
            password="AdjustPass123",
            shop_slug="adjust-tenant-b",
            email="owner@adjust-tenant-b.com",
        )

        adjust_response = other_client.post(
            f"/api/v1/inventory/items/{foreign_item_id}/adjust",
            json={"delta": 1, "reason": "restock"},
        )
        movements_response = other_client.get(
            f"/api/v1/inventory/items/{foreign_item_id}/movements"
        )

    assert adjust_response.status_code == 404
    assert movements_response.status_code == 404


def test_movements_list_newest_first(client: TestClient) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-movements",
        email="owner@adjust-movements.com",
    )
    item_id = _create_item(client, sku="ADJ-005", stock_quantity=5)

    assert _adjust(client, item_id, 2, "restock").status_code == 200
    assert _adjust(client, item_id, -1, "sale").status_code == 200

    response = client.get(f"/api/v1/inventory/items/{item_id}/movements")

    assert response.status_code == 200
    entries = response.json()["entries"]
    assert [entry["delta"] for entry in entries] == [-1, 2]
    assert [entry["reason"] for entry in entries] == ["sale", "restock"]


def test_item_update_rejects_stock_change(client: TestClient) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-edit",
        email="owner@adjust-edit.com",
    )
    item_id = _create_item(client, sku="ADJ-006", stock_quantity=5)

    response = client.put(
        f"/api/v1/inventory/items/{item_id}",
        json={
            "name": "Product ADJ-006",
            "sku": "ADJ-006",
            "category": "Essentials",
            "unit_price_paisa": 15000,
            "stock_quantity": 9,
            "reorder_level": 1,
            "is_active": True,
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Use the stock adjustment endpoint to change stock"
    )
    assert _ledger_rows() == 0


def test_concurrent_adjustments_cannot_drive_stock_negative(
    client: TestClient,
) -> None:
    verified_signup(
        client,
        password="AdjustPass123",
        shop_slug="adjust-race",
        email="owner@adjust-race.com",
    )
    item_id = _create_item(client, sku="ADJ-007", stock_quantity=1)

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(
            executor.map(lambda _: _adjust(client, item_id, -1, "sale"), range(2))
        )

    statuses = sorted(response.status_code for response in responses)
    assert statuses == [200, 409]

    items = client.get("/api/v1/inventory/items").json()["items"]
    assert [item["stock_quantity"] for item in items] == [0]
    entries = client.get(
        f"/api/v1/inventory/items/{item_id}/movements"
    ).json()["entries"]
    assert len(entries) == 1
    assert entries[0]["delta"] == -1
