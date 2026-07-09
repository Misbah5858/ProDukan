from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup



def create_item_payload(*, sku: str, stock_quantity: int, reorder_level: int) -> dict:
    return {
        "name": f"Product {sku}",
        "sku": sku,
        "category": "Essentials",
        "unit_price_paisa": 15000,
        "stock_quantity": stock_quantity,
        "reorder_level": reorder_level,
        "is_active": True,
    }


def test_inventory_overview_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/inventory/overview")

    assert response.status_code == 401
    assert response.json()["detail"] == "Unauthorized"


def test_inventory_create_and_overview_summary(client: TestClient) -> None:
    verified_signup(client, password="InventoryPass123", shop_slug="alpha-stock", email="owner@alpha-stock.com")

    first_item_response = client.post(
        "/api/v1/inventory/items",
        json=create_item_payload(sku="ALPHA-001", stock_quantity=6, reorder_level=2),
    )
    second_item_response = client.post(
        "/api/v1/inventory/items",
        json=create_item_payload(sku="ALPHA-002", stock_quantity=1, reorder_level=4),
    )

    assert first_item_response.status_code == 201
    assert second_item_response.status_code == 201

    overview_response = client.get("/api/v1/inventory/overview")

    assert overview_response.status_code == 200
    overview = overview_response.json()
    assert overview["summary"]["total_products"] == 2
    assert overview["summary"]["active_products"] == 2
    assert overview["summary"]["low_stock_products"] == 1
    assert overview["summary"]["inventory_value_paisa"] == 105000
    assert len(overview["recent_items"]) == 2


def test_inventory_dummy_data_generation_updates_summary(client: TestClient) -> None:
    verified_signup(client, password="InventoryPass123", shop_slug="dummy-stock", email="owner@dummy-stock.com")

    dummy_response = client.post(
        "/api/v1/inventory/items/dummy-data",
        json={"count": 5},
    )

    assert dummy_response.status_code == 201
    assert dummy_response.json()["created_items"] == 5

    overview_response = client.get("/api/v1/inventory/overview")
    items_response = client.get("/api/v1/inventory/items?limit=100")

    assert overview_response.status_code == 200
    assert items_response.status_code == 200
    assert overview_response.json()["summary"]["total_products"] == 5
    assert len(items_response.json()["items"]) == 5


def test_inventory_data_is_scoped_per_tenant() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="InventoryPass123", shop_slug="shop-a", email="owner@shop-a.com")

        create_a = client_a.post(
            "/api/v1/inventory/items",
            json=create_item_payload(sku="A-100", stock_quantity=5, reorder_level=2),
        )
        assert create_a.status_code == 201

    with TestClient(app) as client_b:
        verified_signup(client_b, password="InventoryPass123", shop_slug="shop-b", email="owner@shop-b.com")

        create_b = client_b.post(
            "/api/v1/inventory/items",
            json=create_item_payload(sku="B-200", stock_quantity=9, reorder_level=2),
        )
        assert create_b.status_code == 201

        overview_b = client_b.get("/api/v1/inventory/overview")
        items_b = client_b.get("/api/v1/inventory/items")

        assert overview_b.status_code == 200
        assert items_b.status_code == 200
        assert overview_b.json()["summary"]["total_products"] == 1
        assert items_b.json()["items"][0]["sku"] == "B-200"

        dummy_b = client_b.post(
            "/api/v1/inventory/items/dummy-data",
            json={"count": 3},
        )
        assert dummy_b.status_code == 201

        scoped_overview_b = client_b.get("/api/v1/inventory/overview")
        assert scoped_overview_b.status_code == 200
        assert scoped_overview_b.json()["summary"]["total_products"] == 4

    with TestClient(app) as client_a_again:
        login_a = client_a_again.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": "shop-a",
                "email": "owner@shop-a.com",
                "password": "InventoryPass123",
            },
        )
        assert login_a.status_code == 200

        overview_a = client_a_again.get("/api/v1/inventory/overview")
        items_a = client_a_again.get("/api/v1/inventory/items")

        assert overview_a.status_code == 200
        assert items_a.status_code == 200
        assert overview_a.json()["summary"]["total_products"] == 1
        assert items_a.json()["items"][0]["sku"] == "A-100"


def test_inventory_item_update_and_delete_flow(client: TestClient) -> None:
    verified_signup(client, password="InventoryPass123", shop_slug="edit-stock", email="owner@edit-stock.com")

    create_response = client.post(
        "/api/v1/inventory/items",
        json=create_item_payload(sku="EDIT-001", stock_quantity=8, reorder_level=3),
    )
    assert create_response.status_code == 201
    item_id = create_response.json()["id"]

    update_response = client.put(
        f"/api/v1/inventory/items/{item_id}",
        json={
            "name": "Updated Product Name",
            "sku": "EDIT-001",
            "category": "Updated Essentials",
            "unit_price_paisa": 22000,
            "reorder_level": 5,
            "is_active": False,
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Product Name"
    assert update_response.json()["stock_quantity"] == 8
    assert update_response.json()["is_active"] is False

    stock_change_response = client.put(
        f"/api/v1/inventory/items/{item_id}",
        json={
            "name": "Updated Product Name",
            "sku": "EDIT-001",
            "category": "Updated Essentials",
            "unit_price_paisa": 22000,
            "stock_quantity": 2,
            "reorder_level": 5,
            "is_active": False,
        },
    )
    assert stock_change_response.status_code == 409
    assert stock_change_response.json()["detail"] == (
        "Use the stock adjustment endpoint to change stock"
    )

    delete_response = client.delete(f"/api/v1/inventory/items/{item_id}")
    assert delete_response.status_code == 200
    assert delete_response.json()["deleted_item_id"] == item_id

    active_list = client.get("/api/v1/inventory/items?limit=100&status=active")
    assert active_list.status_code == 200
    assert active_list.json()["items"] == []

    all_list = client.get("/api/v1/inventory/items?limit=100")
    assert all_list.status_code == 200
    assert len(all_list.json()["items"]) == 1
    assert all_list.json()["items"][0]["is_active"] is False


def test_inventory_update_conflict_returns_409(client: TestClient) -> None:
    verified_signup(client, password="InventoryPass123", shop_slug="conflict-stock", email="owner@conflict-stock.com")

    first_item = client.post(
        "/api/v1/inventory/items",
        json=create_item_payload(sku="SKU-ONE", stock_quantity=4, reorder_level=1),
    )
    second_item = client.post(
        "/api/v1/inventory/items",
        json=create_item_payload(sku="SKU-TWO", stock_quantity=6, reorder_level=2),
    )
    assert first_item.status_code == 201
    assert second_item.status_code == 201

    second_item_id = second_item.json()["id"]
    conflict_response = client.put(
        f"/api/v1/inventory/items/{second_item_id}",
        json={
            "name": "Conflict Product",
            "sku": "SKU-ONE",
            "category": "Essentials",
            "unit_price_paisa": 17000,
            "stock_quantity": 6,
            "reorder_level": 2,
            "is_active": True,
        },
    )
    assert conflict_response.status_code == 409
    assert conflict_response.json()["detail"] == "SKU already exists for this shop"


def test_inventory_update_delete_are_tenant_scoped() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="InventoryPass123", shop_slug="scope-a", email="owner@scope-a.com")

        create_a = client_a.post(
            "/api/v1/inventory/items",
            json=create_item_payload(
                sku="SCOPE-A-1", stock_quantity=5, reorder_level=2
            ),
        )
        assert create_a.status_code == 201
        item_a_id = create_a.json()["id"]

    with TestClient(app) as client_b:
        verified_signup(client_b, password="InventoryPass123", shop_slug="scope-b", email="owner@scope-b.com")

        update_b = client_b.put(
            f"/api/v1/inventory/items/{item_a_id}",
            json={
                "name": "Attempted Cross Tenant Update",
                "sku": "SCOPE-B-TRY",
                "category": "Cross",
                "unit_price_paisa": 10000,
                "stock_quantity": 1,
                "reorder_level": 1,
                "is_active": True,
            },
        )
        delete_b = client_b.delete(f"/api/v1/inventory/items/{item_a_id}")

        assert update_b.status_code == 404
        assert delete_b.status_code == 404
