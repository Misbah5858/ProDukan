import time

from fastapi.testclient import TestClient

from app.core.config import settings

from helpers import verified_signup


def _login(
    client: TestClient,
    *,
    shop_slug: str = "rate-shop",
    email: str = "rate@example.com",
    password: str = "WrongPass123",
    ip: str | None = None,
):
    headers = {"X-Forwarded-For": ip} if ip else {}
    return client.post(
        "/api/v1/auth/login",
        json={"shop_slug": shop_slug, "email": email, "password": password},
        headers=headers,
    )


def test_login_ip_limit_returns_429(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_login_ip_limit", 3)
    monkeypatch.setattr(settings, "rate_limit_login_ip_window_seconds", 60)

    for _ in range(3):
        assert _login(client).status_code == 401

    blocked = _login(client)

    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Too many requests. Please try again later."
    assert int(blocked.headers["retry-after"]) >= 1


def test_login_email_limit_is_shared_across_ips(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "rate_limit_login_ip_limit", 100)
    monkeypatch.setattr(settings, "rate_limit_login_email_limit", 2)
    monkeypatch.setattr(settings, "rate_limit_login_email_window_seconds", 60)

    assert _login(client, ip="1.1.1.1").status_code == 401
    assert _login(client, ip="2.2.2.2").status_code == 401

    blocked = _login(client, ip="3.3.3.3")

    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_login_ip_buckets_are_independent(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_login_ip_limit", 1)
    monkeypatch.setattr(settings, "rate_limit_login_email_limit", 100)

    assert _login(client, ip="1.1.1.1").status_code == 401
    assert _login(client, ip="2.2.2.2").status_code == 401
    assert _login(client, ip="1.1.1.1").status_code == 429


def test_login_succeeds_after_cooldown(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_login_ip_limit", 2)
    monkeypatch.setattr(settings, "rate_limit_login_ip_window_seconds", 1)
    monkeypatch.setattr(settings, "rate_limit_login_email_limit", 100)

    signup_response = verified_signup(
        client,
        shop_slug="rate-shop",
        email="rate@example.com",
        password="RatePass123",
    )
    assert signup_response.status_code == 200

    assert _login(client, password="WrongPass123").status_code == 401
    assert _login(client, password="WrongPass123").status_code == 401
    assert _login(client, password="WrongPass123").status_code == 429

    time.sleep(1.1)

    success = _login(client, password="RatePass123")
    assert success.status_code == 200


def test_signup_start_is_throttled_per_email(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "rate_limit_signup_ip_limit", 100)
    monkeypatch.setattr(settings, "rate_limit_signup_email_limit", 2)
    monkeypatch.setattr(settings, "rate_limit_signup_email_window_seconds", 3600)
    monkeypatch.setattr(
        "app.services.auth_service.send_verification_email",
        lambda *, recipient_email, verification_link: None,
    )

    payload = {
        "owner_name": "Rate Owner",
        "email": "rate-signup@example.com",
        "password": "RateSignup123",
    }

    assert client.post("/api/v1/auth/signup/start", json=payload).status_code == 202
    assert client.post("/api/v1/auth/signup/start", json=payload).status_code == 202

    blocked = client.post("/api/v1/auth/signup/start", json=payload)

    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_signup_complete_is_throttled_per_ip(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "rate_limit_complete_ip_limit", 2)
    monkeypatch.setattr(settings, "rate_limit_complete_ip_window_seconds", 60)

    payload = {
        "verification_token": "invalid-token-but-long-enough-12345",
        "shop_name": "Rate Complete Shop",
    }

    assert client.post("/api/v1/auth/signup/complete", json=payload).status_code == 401
    assert client.post("/api/v1/auth/signup/complete", json=payload).status_code == 401

    blocked = client.post("/api/v1/auth/signup/complete", json=payload)

    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_rate_limiting_can_be_disabled(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setattr(settings, "rate_limit_login_ip_limit", 1)

    assert _login(client).status_code == 401
    assert _login(client).status_code == 401
