from fastapi.testclient import TestClient

from helpers import verified_signup


def test_profile_requires_authentication(client: TestClient) -> None:
    response = client.get("/api/v1/auth/profile")

    assert response.status_code == 401


def test_profile_returns_verified_account(client: TestClient) -> None:
    verified_signup(
        client,
        password="ProfilePass123",
        shop_slug="profile-shop",
        email="owner@profile-shop.com",
    )

    response = client.get("/api/v1/auth/profile")

    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "owner@profile-shop.com"
    assert body["role"] == "owner"
    assert body["is_active"] is True
    assert body["email_verified"] is True
    assert body["phone"] is None
    assert body["bio"] is None


def test_profile_update_persists_and_normalizes(client: TestClient) -> None:
    verified_signup(
        client,
        password="ProfilePass123",
        shop_slug="profile-update",
        email="owner@profile-update.com",
    )

    update = client.put(
        "/api/v1/auth/profile",
        json={
            "full_name": "  Updated   Owner  ",
            "phone": "  0300 1234567 ",
            "bio": "Runs the shop.",
        },
    )

    assert update.status_code == 200, update.text
    updated = update.json()
    assert updated["full_name"] == "Updated Owner"
    assert updated["phone"] == "0300 1234567"
    assert updated["bio"] == "Runs the shop."

    reloaded = client.get("/api/v1/auth/profile")
    assert reloaded.status_code == 200
    body = reloaded.json()
    assert body["full_name"] == "Updated Owner"
    assert body["phone"] == "0300 1234567"
    assert body["bio"] == "Runs the shop."


def test_profile_update_rejects_invalid_values(client: TestClient) -> None:
    verified_signup(
        client,
        password="ProfilePass123",
        shop_slug="profile-invalid",
        email="owner@profile-invalid.com",
    )

    short_name = client.put(
        "/api/v1/auth/profile", json={"full_name": "A", "phone": None, "bio": None}
    )
    long_bio = client.put(
        "/api/v1/auth/profile",
        json={"full_name": "Valid Name", "phone": None, "bio": "x" * 281},
    )

    assert short_name.status_code == 422
    assert long_bio.status_code == 422


def test_profile_update_does_not_change_email_or_role(client: TestClient) -> None:
    verified_signup(
        client,
        password="ProfilePass123",
        shop_slug="profile-safe",
        email="owner@profile-safe.com",
    )

    update = client.put(
        "/api/v1/auth/profile",
        json={
            "full_name": "Still Owner",
            "phone": None,
            "bio": None,
            "email": "attacker@example.com",
            "role": "staff",
        },
    )

    assert update.status_code == 200, update.text
    body = update.json()
    assert body["email"] == "owner@profile-safe.com"
    assert body["role"] == "owner"
