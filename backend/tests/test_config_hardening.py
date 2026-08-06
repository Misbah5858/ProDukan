import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.http_security import api_docs_urls
from app.schemas.auth import ChangePasswordRequest, SignupStartRequest


def _production_settings(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "jwt_secret": "x" * 64,
        "auth_cookie_secure": True,
        "cors_origins": ["https://produkan.app"],
        "trusted_hosts": ["produkan.app"],
    }
    values.update(overrides)
    return Settings(**values)


def test_placeholder_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        _production_settings(jwt_secret="replace-me")


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        _production_settings(jwt_secret="x" * 31)


def test_insecure_cookie_is_rejected_outside_development() -> None:
    with pytest.raises(ValidationError, match="AUTH_COOKIE_SECURE"):
        _production_settings(auth_cookie_secure=False)


def test_secure_production_settings_pass() -> None:
    settings = _production_settings()
    assert settings.app_env == "production"
    assert settings.auth_cookie_secure is True


def test_wildcard_cors_origin_is_rejected() -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        _production_settings(cors_origins=["*"])


def test_security_headers_are_present(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "camera=()" in response.headers["permissions-policy"]
    assert response.headers["cross-origin-resource-policy"] == "same-site"


def test_trusted_host_rejects_unknown_host(client: TestClient) -> None:
    response = client.get("/", headers={"Host": "evil.example"})

    assert response.status_code == 400


def test_origin_check_blocks_cross_site_post(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://evil.example"},
        json={},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Origin not allowed"


def test_origin_check_allows_configured_origin(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://localhost:3000"},
        json={
            "shop_slug": "origin-shop",
            "email": "origin@example.com",
            "password": "OriginPass123",
        },
    )

    assert response.status_code == 401


def test_origin_check_does_not_block_safe_requests(client: TestClient) -> None:
    response = client.get("/", headers={"Origin": "https://evil.example"})

    assert response.status_code == 200


def test_origin_check_blocks_cross_site_referer(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        headers={"Referer": "https://evil.example/login"},
        json={},
    )

    assert response.status_code == 403


def test_api_docs_are_disabled_outside_development() -> None:
    assert api_docs_urls("production") == (None, None, None)
    assert api_docs_urls("staging") == (None, None, None)
    assert api_docs_urls("development") == ("/docs", "/redoc", "/openapi.json")
    assert api_docs_urls("test") == ("/docs", "/redoc", "/openapi.json")


def test_docs_are_available_in_test_environment(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_signup_password_over_72_bytes_is_rejected() -> None:
    with pytest.raises(ValidationError, match="72 bytes"):
        SignupStartRequest(
            owner_name="Owner Name",
            email="owner@example.com",
            password=("a" * 72) + "1",
        )


def test_change_password_over_72_bytes_is_rejected() -> None:
    with pytest.raises(ValidationError, match="72 bytes"):
        ChangePasswordRequest(
            current_password="OldPass123",
            new_password=("a" * 72) + "1",
        )


def test_cors_preflight_allows_configured_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_preflight_rejects_unknown_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
