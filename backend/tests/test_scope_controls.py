from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.models.shop import Shop

from helpers import verified_signup


def test_dummy_data_is_hidden_in_production(
    client: TestClient, monkeypatch
) -> None:
    verified_signup(
        client,
        password="ScopePass123",
        shop_slug="scope-prod",
        email="owner@scope-prod.com",
    )

    monkeypatch.setattr(settings, "app_env", "production")
    inventory = client.post(
        "/api/v1/inventory/items/dummy-data", json={"count": 1}
    )
    payroll = client.post(
        "/api/v1/payroll/entries/dummy-data", json={"count": 1}
    )
    sales = client.post("/api/v1/sales/orders/dummy-data", json={"count": 1})

    assert inventory.status_code == 404
    assert payroll.status_code == 404
    assert sales.status_code == 404


def test_dummy_data_still_works_outside_production(client: TestClient) -> None:
    verified_signup(
        client,
        password="ScopePass123",
        shop_slug="scope-dev",
        email="owner@scope-dev.com",
    )

    response = client.post(
        "/api/v1/inventory/items/dummy-data", json={"count": 2}
    )

    assert response.status_code == 201
    assert response.json()["created_items"] == 2


def test_shop_model_and_database_have_no_tenant_database_column() -> None:
    assert not hasattr(Shop, "tenant_db_name")
    with engine.connect() as connection:
        count = connection.execute(
            text(
                "SELECT count(*) FROM information_schema.columns "
                "WHERE table_name = 'shops' AND column_name = 'tenant_db_name'"
            )
        ).scalar()
    assert count == 0
