from fastapi.testclient import TestClient
from sqlalchemy import insert

from app.core.database import SessionLocal
from app.models.inventory_item import InventoryItem

from helpers import verified_signup


def _seed_items(
    shop_id: str, *, count: int, prefix: str, category: str | None = None
) -> None:
    rows = [
        {
            "shop_id": shop_id,
            "name": f"{prefix} Product {index:05d}",
            "sku": f"{prefix}-{index:05d}",
            "category": category
            or ("Bulk" if index % 2 == 0 else "Other"),
            "unit_price_paisa": 1000 + index,
            "stock_quantity": index % 50,
            "reorder_level": 5,
            "is_active": index % 10 != 0,
        }
        for index in range(count)
    ]
    with SessionLocal() as db:
        db.execute(insert(InventoryItem), rows)
        db.commit()


def _shop_id(client: TestClient) -> str:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    return response.json()["shop"]["id"]


def _seed_large_shop(client: TestClient) -> str:
    verified_signup(
        client,
        password="PagePass123",
        shop_slug="page-shop",
        email="owner@page-shop.com",
    )
    shop_id = _shop_id(client)
    _seed_items(shop_id, count=10_000, prefix="BULK")
    return shop_id


def test_pagination_is_bounded_over_10k_rows(client: TestClient) -> None:
    _seed_large_shop(client)

    first_page = client.get("/api/v1/inventory/items?limit=20&offset=0")

    assert first_page.status_code == 200
    body = first_page.json()
    assert len(body["items"]) == 20
    assert body["total"] == 10_000
    assert body["limit"] == 20

    last_page = client.get("/api/v1/inventory/items?limit=20&offset=9980")
    assert last_page.status_code == 200
    assert len(last_page.json()["items"]) == 20

    tail_page = client.get("/api/v1/inventory/items?limit=20&offset=9990")
    assert tail_page.status_code == 200
    assert len(tail_page.json()["items"]) == 10

    beyond_page = client.get("/api/v1/inventory/items?limit=20&offset=10_000")
    assert beyond_page.status_code == 200
    assert beyond_page.json()["items"] == []
    assert beyond_page.json()["total"] == 10_000


def test_search_and_filters_count_and_sort(client: TestClient) -> None:
    _seed_large_shop(client)

    name_search = client.get("/api/v1/inventory/items?q=product%2000007&limit=100")
    assert name_search.status_code == 200
    assert [item["sku"] for item in name_search.json()["items"]] == ["BULK-00007"]

    sku_search = client.get("/api/v1/inventory/items?q=bulk-09999")
    assert sku_search.status_code == 200
    assert sku_search.json()["total"] == 1

    category_filter = client.get("/api/v1/inventory/items?category=Bulk&limit=100")
    assert category_filter.status_code == 200
    assert category_filter.json()["total"] == 5_000

    active_only = client.get(
        "/api/v1/inventory/items?status=active&limit=100"
    )
    inactive_only = client.get(
        "/api/v1/inventory/items?status=inactive&limit=100"
    )
    assert active_only.json()["total"] == 9_000
    assert inactive_only.json()["total"] == 1_000

    sorted_names = client.get("/api/v1/inventory/items?sort=name&limit=5")
    assert sorted_names.status_code == 200
    names = [item["name"] for item in sorted_names.json()["items"]]
    assert names == sorted(names)


def test_wildcards_in_search_are_escaped(client: TestClient) -> None:
    _seed_large_shop(client)

    response = client.get("/api/v1/inventory/items?q=%25")

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_filters_do_not_leak_across_tenants(client: TestClient) -> None:
    first_shop_id = _seed_large_shop(client)

    with TestClient(client.app) as other_client:
        verified_signup(
            other_client,
            password="PagePass123",
            shop_slug="page-shop-b",
            email="owner@page-shop-b.com",
        )
        other_shop_id = _shop_id(other_client)
        _seed_items(other_shop_id, count=3, prefix="SMALL", category="SmallOnly")

        assert other_client.get(
            "/api/v1/inventory/items?limit=100"
        ).json()["total"] == 3
        assert other_client.get(
            "/api/v1/inventory/items?q=BULK-&limit=100"
        ).json()["total"] == 0
        assert other_client.get(
            "/api/v1/inventory/items?category=Bulk"
        ).json()["total"] == 0

    assert first_shop_id != other_shop_id


def test_invalid_query_parameters_are_rejected(client: TestClient) -> None:
    _seed_large_shop(client)

    assert client.get("/api/v1/inventory/items?limit=101").status_code == 422
    assert client.get("/api/v1/inventory/items?offset=-1").status_code == 422
    assert client.get("/api/v1/inventory/items?sort=bogus").status_code == 422
    assert (
        client.get("/api/v1/inventory/items?status=deleted").status_code == 422
    )
