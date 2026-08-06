import logging

from fastapi.testclient import TestClient

from app.main import app
from app.services import notification_service
from app.services.notification_service import NotificationDeliveryError

from helpers import verified_signup


PROVIDER_ID = "re_test_provider_id"


def _sent_capture(monkeypatch) -> list[dict]:
    sent: list[dict] = []

    def fake_send_email(*, recipient_email: str, subject: str, html: str) -> str:
        sent.append(
            {"recipient_email": recipient_email, "subject": subject, "html": html}
        )
        return PROVIDER_ID

    monkeypatch.setattr(notification_service, "send_email", fake_send_email)
    return sent


def _notifications(client: TestClient, **params) -> dict:
    response = client.get("/api/v1/notifications", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _create_item(client: TestClient, *, sku: str, stock: int, reorder: int) -> dict:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Notify {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": 5000,
            "stock_quantity": stock,
            "reorder_level": reorder,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _employee(client: TestClient) -> str:
    response = client.post(
        "/api/v1/payroll/employees",
        json={"name": "Notify Employee", "role_title": "Cashier"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _payroll_entry(client: TestClient, employee_id: str, *, status: str = "paid"):
    return client.post(
        "/api/v1/payroll/entries",
        json={
            "employee_id": employee_id,
            "period_start": "2026-10-01",
            "period_end": "2026-10-31",
            "payment_status": status,
            "payment_method": "cash",
            "gross_salary_paisa": 100000,
            "bonus_paisa": 0,
            "deductions_paisa": 0,
        },
    )


def test_paid_payroll_sends_notification_with_provider_status(
    client: TestClient, monkeypatch
) -> None:
    sent = _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-payroll",
        email="owner@notify-payroll.com",
    )

    response = _payroll_entry(client, _employee(client))
    assert response.status_code == 201, response.text

    rows = _notifications(client, event_type="payroll.processed")
    assert rows["total"] == 1
    row = rows["items"][0]
    assert row["status"] == "sent"
    assert row["provider_id"] == PROVIDER_ID
    assert row["attempts"] == 1
    assert row["sent_at"]
    assert "Notify Employee" in row["body"]
    assert "1,000.00" in row["body"]

    assert len(sent) == 1
    assert sent[0]["recipient_email"] == "owner@notify-payroll.com"
    assert "October" not in sent[0]["subject"]
    assert sent[0]["subject"] == "Payroll processed for 2026-10"


def test_scheduled_payroll_does_not_notify(client: TestClient, monkeypatch) -> None:
    sent = _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-scheduled",
        email="owner@notify-scheduled.com",
    )

    assert _payroll_entry(client, _employee(client), status="scheduled").status_code == 201

    assert _notifications(client)["total"] == 0
    assert sent == []


def test_low_stock_notification_dedupes_within_window(
    client: TestClient, monkeypatch
) -> None:
    sent = _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-low-stock",
        email="owner@notify-low-stock.com",
    )
    item = _create_item(client, sku="LOW-1", stock=5, reorder=5)

    first = client.post(
        f"/api/v1/inventory/items/{item['id']}/adjust",
        json={"delta": -1, "reason": "damage"},
    )
    second = client.post(
        f"/api/v1/inventory/items/{item['id']}/adjust",
        json={"delta": -1, "reason": "damage"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    rows = _notifications(client, event_type="inventory.low_stock")
    assert rows["total"] == 1
    assert rows["items"][0]["status"] == "sent"
    assert "LOW-1" in rows["items"][0]["subject"]
    assert len(sent) == 1


def test_provider_retries_then_succeeds(client: TestClient, monkeypatch) -> None:
    attempts: list[int] = []

    def flaky_send_email(**kwargs) -> str:
        attempts.append(1)
        if len(attempts) < 3:
            raise NotificationDeliveryError("provider unavailable")
        return PROVIDER_ID

    monkeypatch.setattr(notification_service, "send_email", flaky_send_email)
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-retry",
        email="owner@notify-retry.com",
    )
    item = _create_item(client, sku="RETRY-1", stock=2, reorder=1)

    response = client.post(
        f"/api/v1/inventory/items/{item['id']}/adjust",
        json={"delta": -1, "reason": "damage"},
    )

    assert response.status_code == 200
    row = _notifications(client, event_type="inventory.low_stock")["items"][0]
    assert row["status"] == "sent"
    assert row["attempts"] == 3
    assert row["provider_id"] == PROVIDER_ID
    assert row["last_error"] is None
    assert len(attempts) == 3


def test_provider_failure_marks_failed_without_failing_request(
    client: TestClient, monkeypatch
) -> None:
    def failing_send_email(**kwargs) -> str:
        raise NotificationDeliveryError("provider rejected the email")

    monkeypatch.setattr(notification_service, "send_email", failing_send_email)
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-failure",
        email="owner@notify-failure.com",
    )
    item = _create_item(client, sku="FAIL-1", stock=2, reorder=1)

    response = client.post(
        f"/api/v1/inventory/items/{item['id']}/adjust",
        json={"delta": -1, "reason": "damage"},
    )

    assert response.status_code == 200
    row = _notifications(client, event_type="inventory.low_stock")["items"][0]
    assert row["status"] == "failed"
    assert row["attempts"] == 3
    assert row["provider_id"] is None
    assert row["sent_at"] is None
    assert row["last_error"] == "provider rejected the email"


def test_cancelled_order_sends_notification(client: TestClient, monkeypatch) -> None:
    sent = _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-cancel",
        email="owner@notify-cancel.com",
    )
    item = _create_item(client, sku="CANCEL-1", stock=5, reorder=0)
    order = client.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": "Notify Customer",
            "status": "paid",
            "payment_method": "cash",
            "items": [{"product_id": item["id"], "quantity": 1}],
        },
    )
    assert order.status_code == 201, order.text
    order_body = order.json()

    cancelled = client.patch(
        f"/api/v1/sales/orders/{order_body['id']}/status",
        json={"status": "cancelled"},
    )
    assert cancelled.status_code == 200, cancelled.text

    rows = _notifications(client, event_type="sales.order_cancelled")
    assert rows["total"] == 1
    row = rows["items"][0]
    assert row["status"] == "sent"
    assert order_body["order_code"] in row["subject"]
    assert "Notify Customer" in row["body"]
    assert len(sent) == 1


def test_notifications_are_tenant_scoped(client: TestClient, monkeypatch) -> None:
    _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-tenant-a",
        email="owner@notify-tenant-a.com",
    )
    _payroll_entry(client, _employee(client))
    assert _notifications(client)["total"] == 1

    with TestClient(app) as other:
        verified_signup(
            other,
            password="NotifyPass123",
            shop_slug="notify-tenant-b",
            email="owner@notify-tenant-b.com",
        )
        assert _notifications(other)["total"] == 0
        assert _notifications(other, event_type="payroll.processed")["total"] == 0


def test_notification_logs_do_not_contain_recipient(
    client: TestClient, monkeypatch, caplog
) -> None:
    _sent_capture(monkeypatch)
    verified_signup(
        client,
        password="NotifyPass123",
        shop_slug="notify-logs",
        email="owner@notify-logs.com",
    )

    with caplog.at_level(logging.INFO):
        assert _payroll_entry(client, _employee(client)).status_code == 201

    assert "owner@notify-logs.com" not in caplog.text
