from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup


def create_employee(client: TestClient, *, name: str = "Staff Member", code: str | None = None) -> dict:
    payload = {"name": name, "role_title": "Sales Associate"}
    if code is not None:
        payload["code"] = code
    response = client.post("/api/v1/payroll/employees", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def create_entry_payload(
    *,
    employee_id: str,
    period_start: str = "2026-04-01",
    period_end: str = "2026-04-30",
    payment_status: str,
    payment_method: str,
    gross_salary_paisa: int,
    bonus_paisa: int,
    deductions_paisa: int,
) -> dict:
    return {
        "employee_id": employee_id,
        "period_start": period_start,
        "period_end": period_end,
        "payment_status": payment_status,
        "payment_method": payment_method,
        "gross_salary_paisa": gross_salary_paisa,
        "bonus_paisa": bonus_paisa,
        "deductions_paisa": deductions_paisa,
    }


def test_payroll_overview_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/payroll/overview")

    assert response.status_code == 401
    assert response.json()["detail"] == "Unauthorized"


def test_payroll_create_and_overview_summary(client: TestClient) -> None:
    verified_signup(client, password="PayrollPass123", shop_slug="alpha-payroll", email="owner@alpha-payroll.com")
    first_employee = create_employee(client, name="First Staff")
    second_employee = create_employee(client, name="Second Staff")

    create_paid = client.post(
        "/api/v1/payroll/entries",
        json=create_entry_payload(
            employee_id=first_employee["id"],
            payment_status="paid",
            payment_method="bank_transfer",
            gross_salary_paisa=500000,
            bonus_paisa=20000,
            deductions_paisa=10000,
        ),
    )
    create_scheduled = client.post(
        "/api/v1/payroll/entries",
        json=create_entry_payload(
            employee_id=second_employee["id"],
            payment_status="scheduled",
            payment_method="cash",
            gross_salary_paisa=350000,
            bonus_paisa=0,
            deductions_paisa=5000,
        ),
    )

    assert create_paid.status_code == 201
    assert create_scheduled.status_code == 201
    assert create_paid.json()["net_salary_paisa"] == 510000
    assert create_scheduled.json()["net_salary_paisa"] == 345000
    assert create_paid.json()["employee_code"] == first_employee["code"]
    assert create_paid.json()["cycle_label"] == "2026-04"

    overview_response = client.get("/api/v1/payroll/overview")
    list_response = client.get("/api/v1/payroll/entries")

    assert overview_response.status_code == 200
    assert list_response.status_code == 200

    overview = overview_response.json()
    assert overview["summary"]["total_staff"] == 2
    assert overview["summary"]["total_entries"] == 2
    assert overview["summary"]["paid_entries"] == 1
    assert overview["summary"]["scheduled_entries"] == 1
    assert overview["summary"]["on_hold_entries"] == 0
    assert overview["summary"]["total_committed_paisa"] == 855000
    assert overview["summary"]["total_paid_paisa"] == 510000
    assert len(list_response.json()["items"]) == 2


def test_payroll_dummy_data_generation(client: TestClient) -> None:
    verified_signup(client, password="PayrollPass123", shop_slug="dummy-payroll", email="owner@dummy-payroll.com")

    dummy_response = client.post(
        "/api/v1/payroll/entries/dummy-data",
        json={"count": 12},
    )
    assert dummy_response.status_code == 201
    assert dummy_response.json()["created_entries"] == 12

    overview_response = client.get("/api/v1/payroll/overview")
    assert overview_response.status_code == 200
    assert overview_response.json()["summary"]["total_entries"] == 12


def test_payroll_period_conflict_is_rejected(client: TestClient) -> None:
    verified_signup(client, password="PayrollPass123", shop_slug="conflict-payroll", email="owner@conflict-payroll.com")
    employee = create_employee(client, code="EMP-200")

    first_create = client.post(
        "/api/v1/payroll/entries",
        json=create_entry_payload(
            employee_id=employee["id"],
            payment_status="scheduled",
            payment_method="bank_transfer",
            gross_salary_paisa=250000,
            bonus_paisa=10000,
            deductions_paisa=5000,
        ),
    )
    duplicate_create = client.post(
        "/api/v1/payroll/entries",
        json=create_entry_payload(
            employee_id=employee["id"],
            payment_status="paid",
            payment_method="bank_transfer",
            gross_salary_paisa=250000,
            bonus_paisa=10000,
            deductions_paisa=5000,
        ),
    )

    assert first_create.status_code == 201
    assert duplicate_create.status_code == 409
    assert (
        duplicate_create.json()["detail"]
        == "Employee payroll record already exists for this period"
    )


def test_payroll_data_is_scoped_per_tenant() -> None:
    with TestClient(app) as client_a:
        verified_signup(client_a, password="PayrollPass123", shop_slug="payroll-a", email="owner@payroll-a.com")
        employee_a = create_employee(client_a, code="A-100")

        create_a = client_a.post(
            "/api/v1/payroll/entries",
            json=create_entry_payload(
                employee_id=employee_a["id"],
                payment_status="paid",
                payment_method="bank_transfer",
                gross_salary_paisa=400000,
                bonus_paisa=5000,
                deductions_paisa=5000,
            ),
        )
        assert create_a.status_code == 201

    with TestClient(app) as client_b:
        verified_signup(client_b, password="PayrollPass123", shop_slug="payroll-b", email="owner@payroll-b.com")
        employee_b = create_employee(client_b, code="B-200")

        create_b = client_b.post(
            "/api/v1/payroll/entries",
            json=create_entry_payload(
                employee_id=employee_b["id"],
                payment_status="paid",
                payment_method="cash",
                gross_salary_paisa=300000,
                bonus_paisa=0,
                deductions_paisa=0,
            ),
        )
        assert create_b.status_code == 201

        overview_b = client_b.get("/api/v1/payroll/overview")
        assert overview_b.status_code == 200
        assert overview_b.json()["summary"]["total_entries"] == 1

    with TestClient(app) as client_a_again:
        login_a = client_a_again.post(
            "/api/v1/auth/login",
            json={
                "shop_slug": "payroll-a",
                "email": "owner@payroll-a.com",
                "password": "PayrollPass123",
            },
        )
        assert login_a.status_code == 200

        overview_a = client_a_again.get("/api/v1/payroll/overview")
        assert overview_a.status_code == 200
        assert overview_a.json()["summary"]["total_entries"] == 1
        assert overview_a.json()["summary"]["total_paid_paisa"] == 400000
