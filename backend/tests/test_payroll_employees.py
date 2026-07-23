from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup


def _employee(client: TestClient, **overrides):
    payload = {
        "name": "Ayesha Khan",
        "role_title": "Cashier",
        "phone": "0300 1234567",
        **overrides,
    }
    return client.post("/api/v1/payroll/employees", json=payload)


def _entry(client: TestClient, employee_id: str, *, month: str = "2026-05"):
    return client.post(
        "/api/v1/payroll/entries",
        json={
            "employee_id": employee_id,
            "period_start": f"{month}-01",
            "period_end": f"{month}-28",
            "payment_status": "scheduled",
            "payment_method": "cash",
            "gross_salary_paisa": 100000,
            "bonus_paisa": 0,
            "deductions_paisa": 0,
        },
    )


def test_employee_create_list_update_and_deactivate(client: TestClient) -> None:
    verified_signup(
        client,
        password="EmpPass123",
        shop_slug="emp-crud",
        email="owner@emp-crud.com",
    )

    created = _employee(client)
    assert created.status_code == 201, created.text
    employee = created.json()
    assert employee["code"].startswith("EMP-")
    assert employee["phone"] == "0300 1234567"

    listed = client.get("/api/v1/payroll/employees")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["items"]] == [employee["id"]]

    updated = client.put(
        f"/api/v1/payroll/employees/{employee['id']}",
        json={
            "name": "Ayesha Khan",
            "role_title": "Shift Lead",
            "phone": None,
            "is_active": True,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["role_title"] == "Shift Lead"
    assert updated.json()["phone"] is None

    deactivated = client.delete(f"/api/v1/payroll/employees/{employee['id']}")
    assert deactivated.status_code == 200
    assert deactivated.json()["deleted_employee_id"] == employee["id"]

    active_list = client.get("/api/v1/payroll/employees?status=active")
    inactive_list = client.get("/api/v1/payroll/employees?status=inactive")
    assert active_list.json()["items"] == []
    assert [item["id"] for item in inactive_list.json()["items"]] == [employee["id"]]


def test_employee_code_conflict_and_validation(client: TestClient) -> None:
    verified_signup(
        client,
        password="EmpPass123",
        shop_slug="emp-code",
        email="owner@emp-code.com",
    )

    first = _employee(client, code="EMP-FIXED")
    duplicate = _employee(client, code="EMP-FIXED")

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Employee code already exists for this shop"
    assert _employee(client, role_title="X").status_code == 422


def test_employee_history_only_returns_that_employee(client: TestClient) -> None:
    verified_signup(
        client,
        password="EmpPass123",
        shop_slug="emp-history",
        email="owner@emp-history.com",
    )
    first = _employee(client, name="First Employee").json()
    second = _employee(client, name="Second Employee").json()

    assert _entry(client, first["id"], month="2026-04").status_code == 201
    assert _entry(client, first["id"], month="2026-05").status_code == 201
    assert _entry(client, second["id"], month="2026-04").status_code == 201

    history = client.get(f"/api/v1/payroll/employees/{first['id']}/history")

    assert history.status_code == 200
    labels = [item["cycle_label"] for item in history.json()["items"]]
    assert labels == ["2026-05", "2026-04"]
    assert all(
        item["employee_id"] == first["id"] for item in history.json()["items"]
    )


def test_inactive_employee_cannot_get_new_payroll(client: TestClient) -> None:
    verified_signup(
        client,
        password="EmpPass123",
        shop_slug="emp-inactive",
        email="owner@emp-inactive.com",
    )
    employee = _employee(client).json()
    client.delete(f"/api/v1/payroll/employees/{employee['id']}")

    response = _entry(client, employee["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == "Employee is inactive"


def test_invalid_period_is_rejected(client: TestClient) -> None:
    verified_signup(
        client,
        password="EmpPass123",
        shop_slug="emp-period",
        email="owner@emp-period.com",
    )
    employee = _employee(client).json()

    response = client.post(
        "/api/v1/payroll/entries",
        json={
            "employee_id": employee["id"],
            "period_start": "2026-05-31",
            "period_end": "2026-05-01",
            "payment_status": "scheduled",
            "payment_method": "cash",
            "gross_salary_paisa": 100000,
        },
    )

    assert response.status_code == 422


def test_cross_tenant_employee_is_not_found() -> None:
    with TestClient(app) as client_a:
        verified_signup(
            client_a,
            password="EmpPass123",
            shop_slug="emp-tenant-a",
            email="owner@emp-tenant-a.com",
        )
        foreign_employee = _employee(client_a).json()

    with TestClient(app) as client_b:
        verified_signup(
            client_b,
            password="EmpPass123",
            shop_slug="emp-tenant-b",
            email="owner@emp-tenant-b.com",
        )

        entry_response = _entry(client_b, foreign_employee["id"])
        history_response = client_b.get(
            f"/api/v1/payroll/employees/{foreign_employee['id']}/history"
        )
        update_response = client_b.put(
            f"/api/v1/payroll/employees/{foreign_employee['id']}",
            json={
                "name": "Hijack",
                "role_title": "Owner",
                "phone": None,
                "is_active": True,
            },
        )

    assert entry_response.status_code == 404
    assert history_response.status_code == 404
    assert update_response.status_code == 404
