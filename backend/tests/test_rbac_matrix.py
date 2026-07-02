"""Owner/manager/staff permission matrix.

The matrix below is the executable copy of docs/rbac.md. Any route added without
a classification fails test_every_route_is_classified, which keeps authorization
default-deny as the codebase grows.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup

DOC_PATH = Path(__file__).resolve().parents[1] / "docs" / "rbac.md"
FAKE_ID = "00000000-0000-0000-0000-000000000000"

PUBLIC = "public"
SESSION = "session"
MANAGER = "manager+"
OWNER = "owner"

MATRIX: dict[tuple[str, str], str] = {
    ("POST", "/api/v1/auth/signup/start"): PUBLIC,
    ("POST", "/api/v1/auth/signup/complete"): PUBLIC,
    ("POST", "/api/v1/auth/login"): PUBLIC,
    ("POST", "/api/v1/auth/refresh"): PUBLIC,
    ("GET", "/api/v1/auth/google/login/url"): PUBLIC,
    ("GET", "/api/v1/auth/google/signup/url"): PUBLIC,
    ("POST", "/api/v1/auth/google/login"): PUBLIC,
    ("POST", "/api/v1/auth/google/signup"): PUBLIC,
    ("GET", "/api/v1/auth/me"): SESSION,
    ("GET", "/api/v1/auth/profile"): SESSION,
    ("PUT", "/api/v1/auth/profile"): SESSION,
    ("POST", "/api/v1/auth/password"): SESSION,
    ("POST", "/api/v1/auth/logout"): PUBLIC,
    ("GET", "/api/v1/audit"): OWNER,
    ("GET", "/api/v1/notifications"): MANAGER,
    ("GET", "/api/v1/health/live"): PUBLIC,
    ("GET", "/api/v1/health/ready"): PUBLIC,
    ("GET", "/api/v1/inventory/overview"): SESSION,
    ("GET", "/api/v1/inventory/items"): SESSION,
    ("POST", "/api/v1/inventory/items"): MANAGER,
    ("PUT", "/api/v1/inventory/items/{item_id}"): MANAGER,
    ("POST", "/api/v1/inventory/items/{item_id}/adjust"): SESSION,
    ("GET", "/api/v1/inventory/items/{item_id}/movements"): SESSION,
    ("DELETE", "/api/v1/inventory/items/{item_id}"): MANAGER,
    ("POST", "/api/v1/inventory/items/dummy-data"): MANAGER,
    ("GET", "/api/v1/payroll/overview"): MANAGER,
    ("GET", "/api/v1/payroll/employees"): MANAGER,
    ("POST", "/api/v1/payroll/employees"): MANAGER,
    ("PUT", "/api/v1/payroll/employees/{employee_id}"): MANAGER,
    ("DELETE", "/api/v1/payroll/employees/{employee_id}"): MANAGER,
    ("GET", "/api/v1/payroll/employees/{employee_id}/history"): MANAGER,
    ("GET", "/api/v1/payroll/entries"): MANAGER,
    ("POST", "/api/v1/payroll/entries"): MANAGER,
    ("POST", "/api/v1/payroll/entries/dummy-data"): MANAGER,
    ("GET", "/api/v1/reports/overview"): MANAGER,
    ("GET", "/api/v1/reports/export"): MANAGER,
    ("GET", "/api/v1/sales/overview"): SESSION,
    ("GET", "/api/v1/sales/orders"): SESSION,
    ("POST", "/api/v1/sales/orders"): SESSION,
    ("PATCH", "/api/v1/sales/orders/{order_id}/status"): MANAGER,
    ("POST", "/api/v1/sales/orders/dummy-data"): MANAGER,
    ("GET", "/api/v1/shops/profile"): SESSION,
    ("PUT", "/api/v1/shops/profile"): OWNER,
    ("GET", "/api/v1/shops/members"): MANAGER,
    ("POST", "/api/v1/shops/members"): OWNER,
    ("DELETE", "/api/v1/shops/members/{member_id}"): OWNER,
    ("GET", "/api/v1/website/templates"): SESSION,
    ("GET", "/api/v1/website/config"): SESSION,
    ("PUT", "/api/v1/website/config"): MANAGER,
    ("PUT", "/api/v1/website/template"): MANAGER,
    ("PUT", "/api/v1/website/publish"): MANAGER,
    ("GET", "/api/v1/website/public/{shop_slug}"): PUBLIC,
}

ALLOWED_ROLES = {
    SESSION: {"owner", "manager", "staff"},
    MANAGER: {"owner", "manager"},
    OWNER: {"owner"},
}

# Public routes that still answer 401 when the credential they consume is absent.
PUBLIC_BUT_401_WITHOUT_CREDENTIAL = {("POST", "/api/v1/auth/refresh")}


def _concrete(path: str) -> str:
    return path.replace("{item_id}", FAKE_ID).replace(
        "{employee_id}", FAKE_ID
    ).replace("{order_id}", FAKE_ID).replace("{member_id}", FAKE_ID).replace(
        "{shop_slug}", "rbac-shop"
    )


def _request(client: TestClient, method: str, path: str):
    return client.request(method, _concrete(path), json={})


def _member(client: TestClient, *, email: str, role: str) -> dict:
    response = client.post(
        "/api/v1/shops/members",
        json={
            "full_name": f"{role.title()} Rbac",
            "email": email,
            "password": "MemberPass123",
            "role": role,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _login(shop_slug: str, email: str) -> TestClient:
    session = TestClient(app)
    response = session.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": shop_slug,
            "email": email,
            "password": "MemberPass123",
        },
    )
    assert response.status_code == 200, response.text
    return session


@pytest.fixture
def roles(client: TestClient) -> dict[str, TestClient]:
    verified_signup(
        client,
        password="OwnerPass123",
        shop_slug="rbac-shop",
        email="owner@rbac-shop.com",
    )
    manager = _member(client, email="manager@rbac-shop.com", role="manager")
    staff = _member(client, email="staff@rbac-shop.com", role="staff")
    return {
        "owner": client,
        "manager": _login("rbac-shop", manager["email"]),
        "staff": _login("rbac-shop", staff["email"]),
    }


def test_every_route_is_classified() -> None:
    registered = {
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        if path.startswith("/api/v1")
        for method in operations
    }
    classified = set(MATRIX)

    assert registered - classified == set(), "routes missing from the matrix"
    assert classified - registered == set(), "matrix lists routes that do not exist"


def test_matrix_matches_documented_matrix() -> None:
    documented = DOC_PATH.read_text(encoding="utf-8")
    missing = [path for _, path in MATRIX if path not in documented]
    assert missing == [], f"docs/rbac.md is missing: {missing}"


def test_anonymous_access_follows_matrix() -> None:
    anonymous = TestClient(app)
    failures = []
    for method, path in MATRIX:
        response = _request(anonymous, method, path)
        denied = response.status_code in {401, 403}
        if MATRIX[(method, path)] == PUBLIC:
            if denied and (method, path) not in PUBLIC_BUT_401_WITHOUT_CREDENTIAL:
                failures.append((method, path, response.status_code))
        elif not denied:
            failures.append((method, path, response.status_code))
    assert failures == []


@pytest.mark.parametrize("role", ["owner", "manager", "staff"])
def test_role_access_follows_matrix(roles, role: str) -> None:
    session = roles[role]
    failures = []
    for method, path in MATRIX:
        requirement = MATRIX[(method, path)]
        if requirement == PUBLIC:
            continue
        response = _request(session, method, path)
        allowed = role in ALLOWED_ROLES[requirement]
        if allowed and response.status_code in {401, 403}:
            failures.append((method, path, "unexpectedly denied", response.status_code))
        if not allowed and response.status_code != 403:
            failures.append((method, path, "expected 403", response.status_code))
    assert failures == []


def test_staff_operational_actions_work_but_admin_is_denied(roles) -> None:
    owner = roles["owner"]
    manager = roles["manager"]
    staff = roles["staff"]

    item = owner.post(
        "/api/v1/inventory/items",
        json={
            "name": "Rbac Item",
            "sku": "RBAC-1",
            "category": "Essentials",
            "unit_price_paisa": 5000,
            "stock_quantity": 10,
            "reorder_level": 1,
            "is_active": True,
        },
    )
    assert item.status_code == 201, item.text
    item_id = item.json()["id"]

    adjust = staff.post(
        f"/api/v1/inventory/items/{item_id}/adjust",
        json={"delta": 2, "reason": "restock"},
    )
    assert adjust.status_code == 200, adjust.text
    assert adjust.json()["item"]["stock_quantity"] == 12

    sale = staff.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": "Rbac Customer",
            "status": "paid",
            "payment_method": "cash",
            "items": [{"product_id": item_id, "quantity": 1}],
        },
    )
    assert sale.status_code == 201, sale.text
    order_id = sale.json()["id"]

    employee = owner.post(
        "/api/v1/payroll/employees",
        json={"name": "Rbac Employee", "role_title": "Cashier"},
    )
    assert employee.status_code == 201, employee.text
    employee_id = employee.json()["id"]

    denied = {
        "inventory create": staff.post(
            "/api/v1/inventory/items", json={"name": "Nope"}
        ),
        "inventory update": staff.put(
            f"/api/v1/inventory/items/{item_id}", json={"name": "Nope"}
        ),
        "inventory delete": staff.delete(f"/api/v1/inventory/items/{item_id}"),
        "order status": staff.patch(
            f"/api/v1/sales/orders/{order_id}/status", json={"status": "cancelled"}
        ),
        "payroll overview": staff.get("/api/v1/payroll/overview"),
        "payroll employees": staff.get("/api/v1/payroll/employees"),
        "payroll history": staff.get(
            f"/api/v1/payroll/employees/{employee_id}/history"
        ),
        "payroll entries": staff.get("/api/v1/payroll/entries"),
        "payroll create": staff.post(
            "/api/v1/payroll/employees", json={"name": "Nope", "role_title": "X"}
        ),
        "reports": staff.get("/api/v1/reports/overview"),
        "shop profile write": staff.put(
            "/api/v1/shops/profile", json={"name": "Nope"}
        ),
        "member list": staff.get("/api/v1/shops/members"),
        "member invite": staff.post(
            "/api/v1/shops/members",
            json={
                "full_name": "Nope Member",
                "email": "nope@rbac-shop.com",
                "password": "MemberPass123",
                "role": "staff",
            },
        ),
        "website publish": staff.put("/api/v1/website/publish"),
    }
    assert {name: r.status_code for name, r in denied.items() if r.status_code != 403} == {}

    assert manager.get("/api/v1/payroll/overview").status_code == 200
    assert manager.get("/api/v1/reports/overview").status_code == 200
    assert manager.get("/api/v1/shops/members").status_code == 200
    assert manager.put(
        "/api/v1/shops/profile", json={"name": "Manager Rename"}
    ).status_code == 403
    assert owner.put(
        "/api/v1/shops/profile", json={"name": "Owner Rename"}
    ).status_code == 200


def test_cross_tenant_ids_return_404(client: TestClient) -> None:
    verified_signup(
        client,
        password="OwnerPass123",
        shop_slug="rbac-tenant-a",
        email="owner@rbac-tenant-a.com",
    )
    item_id = client.post(
        "/api/v1/inventory/items",
        json={
            "name": "Tenant A Item",
            "sku": "TENANT-A",
            "category": "Essentials",
            "unit_price_paisa": 5000,
            "stock_quantity": 5,
            "reorder_level": 1,
            "is_active": True,
        },
    ).json()["id"]
    employee_id = client.post(
        "/api/v1/payroll/employees",
        json={"name": "Tenant A Employee", "role_title": "Cashier"},
    ).json()["id"]
    order_id = client.post(
        "/api/v1/sales/orders",
        json={
            "customer_name": "Tenant A Customer",
            "status": "paid",
            "payment_method": "cash",
            "items": [{"product_id": item_id, "quantity": 1}],
        },
    ).json()["id"]
    member_id = client.get("/api/v1/shops/members").json()["items"][0]["id"]

    with TestClient(app) as other:
        verified_signup(
            other,
            password="OwnerPass123",
            shop_slug="rbac-tenant-b",
            email="owner@rbac-tenant-b.com",
        )
        attempts = [
            other.get(f"/api/v1/inventory/items/{item_id}/movements"),
            other.put(
                f"/api/v1/inventory/items/{item_id}",
                json={
                    "name": "Hijack",
                    "sku": "HIJACK-1",
                    "category": "Essentials",
                    "unit_price_paisa": 1,
                    "stock_quantity": 5,
                    "reorder_level": 1,
                    "is_active": True,
                },
            ),
            other.get(f"/api/v1/payroll/employees/{employee_id}/history"),
            other.put(
                f"/api/v1/payroll/employees/{employee_id}",
                json={"name": "Hijack", "role_title": "Owner", "is_active": True},
            ),
            other.patch(
                f"/api/v1/sales/orders/{order_id}/status",
                json={"status": "cancelled"},
            ),
            other.delete(f"/api/v1/shops/members/{member_id}"),
        ]

    assert [response.status_code for response in attempts] == [404] * len(attempts)
