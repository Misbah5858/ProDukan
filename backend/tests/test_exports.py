import csv
import io
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app

from helpers import verified_signup


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


def _item(client: TestClient, *, sku: str) -> dict:
    response = client.post(
        "/api/v1/inventory/items",
        json={
            "name": f"Export {sku}",
            "sku": sku,
            "category": "Essentials",
            "unit_price_paisa": 25000,
            "stock_quantity": 10,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _order(client: TestClient, *, sku: str, quantity: int = 1) -> dict:
    item = _item(client, sku=sku)
    response = client.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": f"Export Customer {sku}",
            "status": "paid",
            "payment_method": "cash",
            "items": [{"product_id": item["id"], "quantity": quantity}],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _export(client: TestClient, **params):
    return client.get("/api/v1/reports/export", params=params)


def test_sales_csv_export_parses_and_contains_rows(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-sales",
        email="owner@export-sales.com",
    )
    order = _order(client, sku="EXP-1", quantity=2)

    response = _export(
        client, type="sales", format="csv", start=_today(), end=_today()
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "produkan-sales-" in response.headers["content-disposition"]
    assert response.headers["x-export-truncated"] == "false"

    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows[0] == [
        "Order Code",
        "Created At",
        "Customer",
        "Status",
        "Payment Method",
        "Total (paisa)",
    ]
    assert len(rows) == 2
    assert rows[1][0] == order["order_code"]
    assert rows[1][5] == str(order["total_amount_paisa"])


def test_sales_pdf_export_is_a_valid_pdf_with_title(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-pdf",
        email="owner@export-pdf.com",
    )
    _order(client, sku="PDF-1")

    response = _export(
        client, type="sales", format="pdf", start=_today(), end=_today()
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) >= 1
    text = reader.pages[0].extract_text()
    assert "Sales" in text
    assert "Period:" in text


def test_inventory_payroll_and_audit_exports(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-modules",
        email="owner@export-modules.com",
    )
    item = _item(client, sku="MOD-EXP")
    employee = client.post(
        "/api/v1/payroll/employees",
        json={"name": "Export Employee", "role_title": "Cashier"},
    ).json()
    assert client.post(
        "/api/v1/payroll/entries",
        json={
            "employee_id": employee["id"],
            "period_start": "2026-08-01",
            "period_end": "2026-08-31",
            "payment_status": "paid",
            "payment_method": "cash",
            "gross_salary_paisa": 100000,
            "bonus_paisa": 0,
            "deductions_paisa": 0,
        },
    ).status_code == 201

    inventory_rows = list(
        csv.reader(
            io.StringIO(
                _export(
                    client, type="inventory", format="csv", start=_today(), end=_today()
                ).content.decode("utf-8-sig")
            )
        )
    )
    assert inventory_rows[0][0] == "SKU"
    assert any(row[0] == item["sku"] for row in inventory_rows[1:])

    payroll_rows = list(
        csv.reader(
            io.StringIO(
                _export(
                    client, type="payroll", format="csv", start=_today(), end=_today()
                ).content.decode("utf-8-sig")
            )
        )
    )
    assert payroll_rows[0][0] == "Employee Code"
    assert any(row[0] == employee["code"] for row in payroll_rows[1:])

    audit_response = _export(
        client, type="audit", format="csv", start=_today(), end=_today()
    )
    assert audit_response.status_code == 200
    audit_rows = list(
        csv.reader(io.StringIO(audit_response.content.decode("utf-8-sig")))
    )
    assert audit_rows[0][1] == "Event"
    assert any(row[1] == "auth.signup_complete" for row in audit_rows[1:])


def test_exports_are_tenant_scoped(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-tenant-a",
        email="owner@export-tenant-a.com",
    )
    foreign_order = _order(client, sku="TENANT-EXP")

    with TestClient(app) as other:
        verified_signup(
            other,
            password="ExportPass123",
            shop_slug="export-tenant-b",
            email="owner@export-tenant-b.com",
        )
        response = _export(
            other, type="sales", format="csv", start=_today(), end=_today()
        )

    assert response.status_code == 200
    assert foreign_order["order_code"] not in response.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert rows == [rows[0]]


def test_export_authorization_and_audit_owner_only(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-auth",
        email="owner@export-auth.com",
    )
    staff = client.post(
        "/api/v1/shops/members",
        json={
            "full_name": "Export Staff",
            "email": "staff@export-auth.com",
            "password": "MemberPass123",
            "role": "staff",
        },
    ).json()
    manager = client.post(
        "/api/v1/shops/members",
        json={
            "full_name": "Export Manager",
            "email": "manager@export-auth.com",
            "password": "MemberPass123",
            "role": "manager",
        },
    ).json()

    anonymous = TestClient(app)
    assert _export(
        anonymous, type="sales", format="csv", start=_today(), end=_today()
    ).status_code == 401

    staff_session = TestClient(app)
    assert staff_session.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "export-auth",
            "email": staff["email"],
            "password": "MemberPass123",
        },
    ).status_code == 200
    assert _export(
        staff_session, type="sales", format="csv", start=_today(), end=_today()
    ).status_code == 403

    manager_session = TestClient(app)
    assert manager_session.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "export-auth",
            "email": manager["email"],
            "password": "MemberPass123",
        },
    ).status_code == 200
    assert _export(
        manager_session, type="sales", format="csv", start=_today(), end=_today()
    ).status_code == 200
    assert _export(
        manager_session, type="audit", format="csv", start=_today(), end=_today()
    ).status_code == 403


def test_export_validation(client: TestClient) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-invalid",
        email="owner@export-invalid.com",
    )

    assert _export(client, type="bogus", format="csv").status_code == 422
    assert _export(client, type="sales", format="xlsx").status_code == 422
    assert _export(client, type="sales", format="csv", start=_today()).status_code == 422
    assert (
        _export(
            client,
            type="sales",
            format="csv",
            start="2026-05-10",
            end="2026-05-01",
        ).status_code
        == 422
    )


def test_csv_export_is_bounded(client: TestClient, monkeypatch) -> None:
    verified_signup(
        client,
        password="ExportPass123",
        shop_slug="export-bounded",
        email="owner@export-bounded.com",
    )
    for index in range(3):
        _order(client, sku=f"BOUND-{index}")

    monkeypatch.setattr("app.services.export_service.CSV_ROW_LIMIT", 2)
    response = _export(
        client, type="sales", format="csv", start=_today(), end=_today()
    )

    assert response.status_code == 200
    assert response.headers["x-export-truncated"] == "true"
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))
    assert len(rows) == 3
