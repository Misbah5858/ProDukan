import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.audit import record_audit_event
from app.main import app
from app.core.database import SessionLocal, engine

from helpers import verified_signup


def _create_item(
    client: TestClient, *, sku: str = "AUD-1", stock: int = 10
) -> dict:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Audit {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": 5000,
            "stock_quantity": stock,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _events(client: TestClient, **params) -> dict:
    response = client.get("/api/v1/audit", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _raw_count() -> int:
    with engine.connect() as connection:
        return int(
            connection.execute(text("SELECT count(*) FROM audit_events")).scalar()
        )


def test_successful_mutations_write_audit_rows(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-success",
        email="owner@audit-success.com",
    )
    item = _create_item(client)
    adjusted = client.post(
        f"/api/v1/inventory/items/{item['id']}/adjust",
        json={"delta": -2, "reason": "damage"},
    )
    assert adjusted.status_code == 200, adjusted.text

    employee = client.post(
        "/api/v1/payroll/employees",
        json={"name": "Audit Employee", "role_title": "Cashier"},
    )
    assert employee.status_code == 201, employee.text

    order = client.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": "Audit Customer",
            "status": "paid",
            "payment_method": "cash",
            "items": [{"product_id": item["id"], "quantity": 1}],
        },
    )
    assert order.status_code == 201, order.text

    item_events = _events(client, event_type="inventory.item_create")["items"]
    adjust_events = _events(client, event_type="inventory.stock_adjust")["items"]
    employee_events = _events(client, event_type="payroll.employee_create")["items"]
    order_events = _events(client, event_type="sales.order_create")["items"]

    assert len(item_events) == 1
    assert item_events[0]["outcome"] == "success"
    assert item_events[0]["entity_type"] == "inventory_item"
    assert item_events[0]["entity_id"] == item["id"]
    assert item_events[0]["actor_user_id"]

    assert len(adjust_events) == 1
    assert adjust_events[0]["entity_id"] == item["id"]
    assert adjust_events[0]["metadata"]["delta"] == -2

    assert len(employee_events) == 1
    assert employee_events[0]["entity_type"] == "employee"
    assert employee_events[0]["entity_id"] == employee.json()["id"]

    assert len(order_events) == 1
    assert order_events[0]["entity_type"] == "sales_order"
    assert order_events[0]["entity_id"] == order.json()["id"]


def test_rolled_back_audit_row_is_not_persisted(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-rollback",
        email="owner@audit-rollback.com",
    )
    before = _raw_count()

    with SessionLocal() as db:
        shop_id = client.get("/api/v1/shops/profile").json()["id"]
        record_audit_event(
            db,
            event_type="test.rollback",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=None,
        )
        db.rollback()

    assert _raw_count() == before


def test_failed_mutations_write_audit_rows(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-failure",
        email="owner@audit-failure.com",
    )
    _create_item(client, sku="DUP-1")
    conflict = client.post(
        "/api/v1/inventory/items",
        json={
            "name": "Duplicate",
            "sku": "DUP-1",
            "category": "Essentials",
            "unit_price_paisa": 100,
            "stock_quantity": 1,
            "reorder_level": 0,
            "is_active": True,
        },
    )
    assert conflict.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "audit-failure",
            "email": "owner@audit-failure.com",
            "password": "WrongPass123",
        },
    )
    assert bad_login.status_code == 401

    conflicts = _events(client, event_type="inventory.item_create", outcome="conflict")
    failures = _events(client, event_type="auth.login", outcome="failed")

    assert conflicts["total"] == 1
    assert conflicts["items"][0]["metadata"]["sku"] == "DUP-1"
    assert failures["total"] == 1
    assert failures["items"][0]["metadata"]["reason"] == "invalid_credentials"
    assert failures["items"][0]["metadata"]["email"] == "[redacted]"


def test_audit_rows_are_immutable(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-immutable",
        email="owner@audit-immutable.com",
    )
    event_id = _events(client, event_type="auth.signup_complete")["items"][0]["id"]

    for statement in (
        "UPDATE audit_events SET outcome = 'tampered' WHERE id = :id",
        "DELETE FROM audit_events WHERE id = :id",
    ):
        with engine.begin() as connection:
            with pytest.raises(SQLAlchemyError):
                connection.execute(text(statement), {"id": event_id})

    stored = _events(client, event_type="auth.signup_complete")["items"][0]
    assert stored["outcome"] == "success"
    assert stored["id"] == event_id


def test_audit_read_is_tenant_scoped_and_paginated(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-tenant-a",
        email="owner@audit-tenant-a.com",
    )
    created_ids = [_create_item(client, sku=f"PAGE-{index}")["id"] for index in range(5)]

    first_page = _events(client, event_type="inventory.item_create", limit=2)
    last_page = _events(client, event_type="inventory.item_create", limit=2, offset=4)

    assert first_page["total"] == 5
    assert len(first_page["items"]) == 2
    assert len(last_page["items"]) == 1
    assert {item["entity_id"] for item in first_page["items"]}.issubset(created_ids)

    single = _events(client, event_type="inventory.item_create", entity_id=created_ids[0])
    assert single["total"] == 1
    assert single["items"][0]["entity_id"] == created_ids[0]

    with TestClient(app) as other:
        verified_signup(
            other,
            password="AuditPass123",
            shop_slug="audit-tenant-b",
            email="owner@audit-tenant-b.com",
        )
        foreign = _events(other, event_type="inventory.item_create")

    assert foreign["total"] == 0
    assert foreign["items"] == []


def test_audit_read_rejects_bad_filters(client: TestClient) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-filters",
        email="owner@audit-filters.com",
    )
    assert client.get("/api/v1/audit?limit=0").status_code == 422
    assert client.get("/api/v1/audit?limit=201").status_code == 422
    assert client.get("/api/v1/audit?offset=-1").status_code == 422
    assert client.get("/api/v1/audit?created_from=not-a-date").status_code == 422


def test_metadata_is_redacted_in_rows_and_logs(
    client: TestClient, caplog
) -> None:
    verified_signup(
        client,
        password="AuditPass123",
        shop_slug="audit-redaction",
        email="owner@audit-redaction.com",
    )
    shop_id = client.get("/api/v1/shops/profile").json()["id"]

    with caplog.at_level(logging.INFO, logger="produkan.audit"):
        with SessionLocal() as db:
            record_audit_event(
                db,
                event_type="test.redaction",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=None,
                metadata={
                    "email": "secret@example.com",
                    "password": "SuperSecret123",
                    "customer_name": "Secret Customer",
                    "nested": {"phone": "0300 0000000", "item_id": "keep-me"},
                    "note": "ok",
                },
            )
            db.commit()

    event = _events(client, event_type="test.redaction")["items"][0]
    assert event["metadata"]["email"] == "[redacted]"
    assert event["metadata"]["password"] == "[redacted]"
    assert event["metadata"]["customer_name"] == "[redacted]"
    assert event["metadata"]["nested"]["phone"] == "[redacted]"
    assert event["metadata"]["nested"]["item_id"] == "keep-me"
    assert event["metadata"]["note"] == "ok"

    assert "secret@example.com" not in caplog.text
    assert "SuperSecret123" not in caplog.text
    assert "Secret Customer" not in caplog.text
