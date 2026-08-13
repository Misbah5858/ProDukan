from fastapi.testclient import TestClient

from app.main import app

from helpers import verified_signup


def _member_payload(email: str, role: str, password: str = "MemberPass123") -> dict:
    return {
        "full_name": f"{role.title()} Member",
        "email": email,
        "password": password,
        "role": role,
    }


def _create_member(client: TestClient, *, email: str, role: str) -> dict:
    response = client.post("/api/v1/shops/members", json=_member_payload(email, role))
    assert response.status_code == 201, response.text
    return response.json()


def _member_client(shop_slug: str, email: str, password: str = "MemberPass123") -> TestClient:
    member_client = TestClient(app)
    login = member_client.post(
        "/api/v1/auth/login",
        json={"shop_slug": shop_slug, "email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return member_client


def test_profile_read_and_update_owner_only(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-profile",
        email="owner@shop-profile.com",
    )
    member = _create_member(client, email="manager@shop-profile.com", role="manager")
    manager_client = _member_client("shop-profile", member["email"])

    read = manager_client.get("/api/v1/shops/profile")
    assert read.status_code == 200
    assert read.json()["slug"] == "shop-profile"

    update = client.put(
        "/api/v1/shops/profile",
        json={
            "name": "Profile Shop Updated",
            "address": "12 Main Road",
            "contact_email": "contact@shop-profile.com",
            "contact_phone": "0300 1234567",
        },
    )
    assert update.status_code == 200
    assert update.json()["name"] == "Profile Shop Updated"
    assert update.json()["address"] == "12 Main Road"

    forbidden = manager_client.put(
        "/api/v1/shops/profile", json={"name": "Manager Renamed"}
    )
    assert forbidden.status_code == 403


def test_member_invite_list_and_duplicate_email(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-members",
        email="owner@shop-members.com",
    )

    manager = _create_member(
        client, email="manager@shop-members.com", role="manager"
    )
    staff = _create_member(client, email="staff@shop-members.com", role="staff")

    listed = client.get("/api/v1/shops/members")
    assert listed.status_code == 200
    roles = {item["email"]: item["role"] for item in listed.json()["items"]}
    assert roles == {
        "owner@shop-members.com": "owner",
        "manager@shop-members.com": "manager",
        "staff@shop-members.com": "staff",
    }

    duplicate = client.post(
        "/api/v1/shops/members",
        json=_member_payload("manager@shop-members.com", "staff"),
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "An account with this email already exists"

    invalid_role = client.post(
        "/api/v1/shops/members",
        json=_member_payload("new-owner@shop-members.com", "owner"),
    )
    assert invalid_role.status_code == 422

    manager_client = _member_client("shop-members", manager["email"])
    assert manager_client.get("/api/v1/shops/members").status_code == 200

    staff_client = _member_client("shop-members", staff["email"])
    assert staff_client.get("/api/v1/shops/members").status_code == 403


def test_only_owner_can_invite_or_revoke(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-admin",
        email="owner@shop-admin.com",
    )
    manager = _create_member(client, email="manager@shop-admin.com", role="manager")
    staff = _create_member(client, email="staff@shop-admin.com", role="staff")
    manager_client = _member_client("shop-admin", manager["email"])
    staff_client = _member_client("shop-admin", staff["email"])

    invite = manager_client.post(
        "/api/v1/shops/members",
        json=_member_payload("another@shop-admin.com", "staff"),
    )
    revoke = manager_client.delete(f"/api/v1/shops/members/{staff['id']}")

    assert invite.status_code == 403
    assert revoke.status_code == 403
    assert staff_client.delete(
        f"/api/v1/shops/members/{manager['id']}"
    ).status_code == 403


def test_revoked_member_loses_access_immediately(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-revoke",
        email="owner@shop-revoke.com",
    )
    staff = _create_member(client, email="staff@shop-revoke.com", role="staff")
    staff_client = _member_client("shop-revoke", staff["email"])
    assert staff_client.get("/api/v1/inventory/items").status_code == 200

    revoked = client.delete(f"/api/v1/shops/members/{staff['id']}")
    assert revoked.status_code == 200
    assert revoked.json()["removed_member_id"] == staff["id"]

    after_revoke = staff_client.get("/api/v1/inventory/items")
    assert after_revoke.status_code == 403

    login_after = staff_client.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "shop-revoke",
            "email": staff["email"],
            "password": "MemberPass123",
        },
    )
    assert login_after.status_code == 403


def test_owner_cannot_be_removed(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-owner-guard",
        email="owner@shop-owner-guard.com",
    )

    members = client.get("/api/v1/shops/members").json()["items"]
    owner = next(item for item in members if item["role"] == "owner")

    response = client.delete(f"/api/v1/shops/members/{owner['id']}")

    assert response.status_code == 409
    assert response.json()["detail"] == "The shop owner cannot be removed"


def test_cross_tenant_member_is_not_found(client: TestClient) -> None:
    verified_signup(
        client,
        password="ShopPass123",
        shop_slug="shop-tenant-a",
        email="owner@shop-tenant-a.com",
    )
    foreign_member = _create_member(
        client, email="staff@shop-tenant-a.com", role="staff"
    )

    with TestClient(app) as other_client:
        verified_signup(
            other_client,
            password="ShopPass123",
            shop_slug="shop-tenant-b",
            email="owner@shop-tenant-b.com",
        )
        response = other_client.delete(
            f"/api/v1/shops/members/{foreign_member['id']}"
        )

    assert response.status_code == 404
