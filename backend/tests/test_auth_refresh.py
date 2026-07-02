from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
import jwt

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import generate_refresh_token, hash_refresh_token
from app.repositories.auth_repository import create_refresh_token

from helpers import verified_signup


def _login(
    client: TestClient,
    *,
    shop_slug: str = "refresh-shop",
    email: str = "refresh@example.com",
    password: str = "RefreshPass123",
):
    return client.post(
        "/api/v1/auth/login",
        json={"shop_slug": shop_slug, "email": email, "password": password},
    )


def _set_cookie_header(response, name: str) -> str:
    for header in response.headers.get_list("set-cookie"):
        if header.startswith(f"{name}="):
            return header
    return ""


def _create_account(client: TestClient, *, password: str = "RefreshPass123"):
    response = verified_signup(
        client,
        shop_slug="refresh-shop",
        email="refresh@example.com",
        password=password,
    )
    assert response.status_code == 200
    return response


def test_login_issues_short_access_and_scoped_refresh_cookies(
    client: TestClient,
) -> None:
    _create_account(client)
    response = _login(client)

    assert response.status_code == 200
    access_header = _set_cookie_header(response, settings.auth_cookie_name)
    refresh_header = _set_cookie_header(response, settings.refresh_cookie_name)

    assert "Max-Age=900" in access_header
    assert "Path=/;" in access_header
    assert "Max-Age=604800" in refresh_header
    assert f"Path={settings.refresh_cookie_path}" in refresh_header

    access_token = client.cookies.get(settings.auth_cookie_name)
    claims = jwt.decode(access_token, options={"verify_signature": False})
    assert claims["ver"] == 0

    assert client.get("/api/v1/auth/me").status_code == 200


def test_refresh_rotates_both_tokens(client: TestClient) -> None:
    _create_account(client)
    assert _login(client).status_code == 200
    old_access = client.cookies.get(settings.auth_cookie_name)
    old_refresh = client.cookies.get(settings.refresh_cookie_name)

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    new_access = client.cookies.get(settings.auth_cookie_name)
    new_refresh = client.cookies.get(settings.refresh_cookie_name)
    assert new_access != old_access
    assert new_refresh != old_refresh
    assert client.get("/api/v1/auth/me").status_code == 200


def test_reusing_rotated_refresh_token_revokes_the_family(
    client: TestClient,
) -> None:
    _create_account(client)
    assert _login(client).status_code == 200
    old_refresh = client.cookies.get(settings.refresh_cookie_name)

    assert client.post("/api/v1/auth/refresh").status_code == 200
    new_refresh = client.cookies.get(settings.refresh_cookie_name)

    client.cookies.set(
        settings.refresh_cookie_name, old_refresh, path=settings.refresh_cookie_path
    )
    reuse_response = client.post("/api/v1/auth/refresh")

    assert reuse_response.status_code == 401
    assert reuse_response.json()["detail"] == "Refresh token reuse detected"

    client.cookies.set(
        settings.refresh_cookie_name, new_refresh, path=settings.refresh_cookie_path
    )
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_expired_access_token_can_be_refreshed(
    client: TestClient, monkeypatch
) -> None:
    _create_account(client)
    monkeypatch.setattr(settings, "jwt_expires_minutes", -1)
    assert _login(client).status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401

    monkeypatch.setattr(settings, "jwt_expires_minutes", 15)
    assert client.post("/api/v1/auth/refresh").status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_logout_revokes_access_and_refresh_server_side(
    client: TestClient,
) -> None:
    _create_account(client)
    assert _login(client).status_code == 200
    access_token = client.cookies.get(settings.auth_cookie_name)
    refresh_token = client.cookies.get(settings.refresh_cookie_name)

    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401

    client.cookies.set(settings.auth_cookie_name, access_token, path="/")
    client.cookies.set(
        settings.refresh_cookie_name, refresh_token, path=settings.refresh_cookie_path
    )
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_password_change_invalidates_existing_sessions(
    client: TestClient,
) -> None:
    _create_account(client)
    assert _login(client).status_code == 200
    old_access = client.cookies.get(settings.auth_cookie_name)
    old_refresh = client.cookies.get(settings.refresh_cookie_name)

    wrong_response = client.post(
        "/api/v1/auth/password",
        json={
            "current_password": "WrongCurrent123",
            "new_password": "NewRefresh456",
        },
    )
    assert wrong_response.status_code == 401

    change_response = client.post(
        "/api/v1/auth/password",
        json={
            "current_password": "RefreshPass123",
            "new_password": "NewRefresh456",
        },
    )

    assert change_response.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 200

    client.cookies.set(settings.auth_cookie_name, old_access, path="/")
    client.cookies.set(
        settings.refresh_cookie_name, old_refresh, path=settings.refresh_cookie_path
    )
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/refresh").status_code == 401

    assert _login(client, password="RefreshPass123").status_code == 401
    assert _login(client, password="NewRefresh456").status_code == 200


def test_access_token_without_token_version_is_rejected(
    client: TestClient,
) -> None:
    _create_account(client)
    legacy_token = jwt.encode(
        {
            "sub": "legacy-user",
            "shop_id": "legacy-shop",
            "role": "owner",
            "auth_method": "password",
            "exp": datetime.now(UTC) + timedelta(minutes=15),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    client.cookies.set(settings.auth_cookie_name, legacy_token, path="/")

    assert client.get("/api/v1/auth/me").status_code == 401


def test_refresh_without_cookie_returns_unauthorized(client: TestClient) -> None:
    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired refresh token"


def test_expired_refresh_token_is_rejected(client: TestClient) -> None:
    account = _create_account(client)
    body = account.json()
    raw_token = generate_refresh_token()

    with SessionLocal() as db:
        create_refresh_token(
            db,
            user_id=body["user"]["id"],
            shop_id=body["shop"]["id"],
            family_id="expired-family",
            token_hash=hash_refresh_token(raw_token),
            expires_at=datetime.now(UTC) - timedelta(minutes=1),
        )
        db.commit()

    client.cookies.set(
        settings.refresh_cookie_name, raw_token, path=settings.refresh_cookie_path
    )
    assert client.post("/api/v1/auth/refresh").status_code == 401
