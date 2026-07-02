from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
import jwt
from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import (
    create_signup_verification_token,
    decode_signup_verification_token,
    hash_password,
)
from app.models.pending_signup import PendingSignup
from app.models.shop import Shop
from app.repositories.auth_repository import create_pending_signup


def _start_signup(
    client: TestClient,
    monkeypatch,
    *,
    email: str = "verified@alpha.com",
    password: str = "VerifiedPass123",
    owner_name: str = "Verified Owner",
) -> str:
    captured_link: dict[str, str] = {}

    def fake_send_verification_email(
        *, recipient_email: str, verification_link: str
    ) -> None:
        captured_link["email"] = recipient_email
        captured_link["link"] = verification_link

    monkeypatch.setattr(
        "app.services.auth_service.send_verification_email",
        fake_send_verification_email,
    )

    start_response = client.post(
        "/api/v1/auth/signup/start",
        json={
            "owner_name": owner_name,
            "email": email,
            "password": password,
        },
    )
    assert start_response.status_code == 202
    assert captured_link["email"] == email
    return parse_qs(urlparse(captured_link["link"]).query)["token"][0]


def _complete_signup(
    client: TestClient,
    monkeypatch,
    *,
    email: str = "verified@alpha.com",
    password: str = "VerifiedPass123",
    shop_name: str = "Verified Shop",
):
    token = _start_signup(client, monkeypatch, email=email, password=password)
    return client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": token, "shop_name": shop_name},
    )


def test_legacy_signup_endpoint_is_removed(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "shop_name": "Legacy Shop",
            "shop_slug": "legacy-shop",
            "owner_name": "Legacy Owner",
            "email": "legacy@alpha.com",
            "password": "LegacyPass123",
        },
    )

    assert response.status_code == 404
    assert settings.auth_cookie_name not in response.cookies

    with SessionLocal() as db:
        shop_count = db.scalar(select(func.count()).select_from(Shop))
        assert shop_count == 0


def test_verified_signup_creates_shop_and_session(
    client: TestClient, monkeypatch
) -> None:
    response = _complete_signup(
        client, monkeypatch, shop_name="Alpha Electronics"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["shop"]["slug"] == "alpha-electronics"
    assert body["user"]["role"] == "owner"
    assert body["user"]["email"] == "verified@alpha.com"
    assert body["auth_method"] == "password"
    assert settings.auth_cookie_name in response.cookies


def test_signup_start_rejects_existing_email(client: TestClient, monkeypatch) -> None:
    first_response = _complete_signup(
        client, monkeypatch, email="shared@owner.com", shop_name="Shop One"
    )
    assert first_response.status_code == 200

    duplicate_response = client.post(
        "/api/v1/auth/signup/start",
        json={
            "owner_name": "Second Owner",
            "email": "SHARED@Owner.com",
            "password": "SecondPass123",
        },
    )

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == (
        "An account with this email already exists"
    )


def _complete_pending_signup(
    client: TestClient, *, email: str, shop_name: str
):
    with SessionLocal() as db:
        pending_signup = create_pending_signup(
            db,
            owner_name="Test Owner",
            email=email,
            password_hash=hash_password("TestPass123"),
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        db.commit()
        token = create_signup_verification_token(
            jti=pending_signup.id, email=pending_signup.email
        )

    return client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": token, "shop_name": shop_name},
    )


def test_signup_complete_rejects_duplicate_email(client: TestClient) -> None:
    # Bypass the start guard to prove the database constraint is the backstop.
    first_response = _complete_pending_signup(
        client, email="shared@owner.com", shop_name="Shop One"
    )
    assert first_response.status_code == 200

    duplicate_response = _complete_pending_signup(
        client, email="SHARED@owner.com", shop_name="Shop Two"
    )

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == (
        "Unable to create account with provided information"
    )


def test_login_success(client: TestClient, monkeypatch) -> None:
    signup_response = _complete_signup(client, monkeypatch)
    assert signup_response.status_code == 200

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "verified-shop",
            "email": "verified@alpha.com",
            "password": "VerifiedPass123",
        },
    )

    assert login_response.status_code == 200
    body = login_response.json()
    assert body["user"]["email"] == "verified@alpha.com"
    assert body["shop"]["slug"] == "verified-shop"
    assert body["auth_method"] == "password"
    assert settings.auth_cookie_name in login_response.cookies


def test_login_invalid_password_returns_unauthorized(
    client: TestClient, monkeypatch
) -> None:
    signup_response = _complete_signup(client, monkeypatch)
    assert signup_response.status_code == 200

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "shop_slug": "verified-shop",
            "email": "verified@alpha.com",
            "password": "WrongPass123",
        },
    )

    assert login_response.status_code == 401
    assert login_response.json()["detail"] == "Invalid credentials"


def test_current_session_returns_user_from_cookie(
    client: TestClient, monkeypatch
) -> None:
    signup_response = _complete_signup(client, monkeypatch)
    assert signup_response.status_code == 200

    me_response = client.get("/api/v1/auth/me")

    assert me_response.status_code == 200
    body = me_response.json()
    assert body["shop"]["slug"] == "verified-shop"
    assert body["user"]["email"] == "verified@alpha.com"
    assert body["auth_method"] == "password"


def test_logout_clears_cookie_and_invalidates_session(
    client: TestClient, monkeypatch
) -> None:
    signup_response = _complete_signup(client, monkeypatch)
    assert signup_response.status_code == 200

    logout_response = client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 204

    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 401
    assert me_response.json()["detail"] == "Unauthorized"


def test_google_signup_creates_shop_and_returns_google_auth_method(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        "app.services.auth_service.AuthService._exchange_google_code",
        staticmethod(lambda _: ("google-owner@alpha.com", "Google Owner")),
    )

    url_response = client.get("/api/v1/auth/google/signup/url")
    assert url_response.status_code == 200
    auth_url = url_response.json()["url"]
    state = parse_qs(urlparse(auth_url).query)["state"][0]

    signup_response = client.post(
        "/api/v1/auth/google/signup",
        json={
            "code": "google-auth-code-1234567890",
            "state": state,
            "shop_name": "Google Alpha",
        },
    )

    assert signup_response.status_code == 200
    body = signup_response.json()
    assert body["shop"]["slug"] == "google-alpha"
    assert body["user"]["email"] == "google-owner@alpha.com"
    assert body["auth_method"] == "google"
    assert settings.auth_cookie_name in signup_response.cookies


def test_google_signup_rejects_existing_email(
    client: TestClient, monkeypatch
) -> None:
    first_response = _complete_signup(
        client, monkeypatch, email="google-taken@alpha.com", shop_name="Shop One"
    )
    assert first_response.status_code == 200

    monkeypatch.setattr(
        "app.services.auth_service.AuthService._exchange_google_code",
        staticmethod(lambda _: ("GOOGLE-TAKEN@alpha.com", "Google Owner")),
    )
    url_response = client.get("/api/v1/auth/google/signup/url")
    state = parse_qs(urlparse(url_response.json()["url"]).query)["state"][0]

    duplicate_response = client.post(
        "/api/v1/auth/google/signup",
        json={
            "code": "google-auth-code-1234567890",
            "state": state,
            "shop_name": "Google Duplicate",
        },
    )

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == (
        "An account with this email already exists. Sign in instead."
    )


def test_google_login_returns_google_auth_method(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.services.auth_service.AuthService._exchange_google_code",
        staticmethod(lambda _: ("google-login@alpha.com", "Google Login")),
    )

    signup_url_response = client.get("/api/v1/auth/google/signup/url")
    assert signup_url_response.status_code == 200
    signup_state = parse_qs(urlparse(signup_url_response.json()["url"]).query)["state"][
        0
    ]

    signup_response = client.post(
        "/api/v1/auth/google/signup",
        json={
            "code": "google-signup-code-1234567890",
            "state": signup_state,
            "shop_name": "Google Login Shop",
        },
    )
    assert signup_response.status_code == 200

    login_url_response = client.get("/api/v1/auth/google/login/url")
    assert login_url_response.status_code == 200
    login_state = parse_qs(urlparse(login_url_response.json()["url"]).query)["state"][0]

    login_response = client.post(
        "/api/v1/auth/google/login",
        json={
            "code": "google-login-code-1234567890",
            "state": login_state,
            "shop_slug": "google-login-shop",
        },
    )

    assert login_response.status_code == 200
    body = login_response.json()
    assert body["shop"]["slug"] == "google-login-shop"
    assert body["user"]["email"] == "google-login@alpha.com"
    assert body["auth_method"] == "google"


def test_google_login_rejects_signup_state(client: TestClient) -> None:
    signup_url_response = client.get("/api/v1/auth/google/signup/url")
    assert signup_url_response.status_code == 200
    signup_state = parse_qs(urlparse(signup_url_response.json()["url"]).query)["state"][
        0
    ]

    login_response = client.post(
        "/api/v1/auth/google/login",
        json={
            "code": "google-login-code-1234567890",
            "state": signup_state,
            "shop_slug": "alpha-shop",
        },
    )

    assert login_response.status_code == 401
    assert login_response.json()["detail"] == "Invalid OAuth state"


def test_signup_start_and_complete_flow(client: TestClient, monkeypatch) -> None:
    token = _start_signup(client, monkeypatch)

    complete_response = client.post(
        "/api/v1/auth/signup/complete",
        json={
            "verification_token": token,
            "shop_name": "Verified Shop",
        },
    )

    assert complete_response.status_code == 200
    body = complete_response.json()
    assert body["shop"]["name"] == "Verified Shop"
    assert body["shop"]["slug"].startswith("verified-shop")
    assert body["user"]["email"] == "verified@alpha.com"
    assert body["auth_method"] == "password"
    assert settings.auth_cookie_name in complete_response.cookies


def test_signup_complete_rejects_invalid_verification_token(client: TestClient) -> None:
    complete_response = client.post(
        "/api/v1/auth/signup/complete",
        json={
            "verification_token": "invalid-token-but-long-enough-12345",
            "shop_name": "Invalid Token Shop",
        },
    )

    assert complete_response.status_code == 401
    assert complete_response.json()["detail"] == "Invalid or expired verification token"


def test_signup_verification_token_has_no_password_material() -> None:
    token = create_signup_verification_token(
        jti="pending-signup-id", email="owner@example.com"
    )
    claims = jwt.decode(token, options={"verify_signature": False})

    assert set(claims) == {"purpose", "jti", "email", "exp"}
    assert "password" not in claims
    assert decode_signup_verification_token(token) == {
        "jti": "pending-signup-id",
        "email": "owner@example.com",
    }


def test_signup_complete_replay_returns_conflict(
    client: TestClient, monkeypatch
) -> None:
    token = _start_signup(client, monkeypatch)
    payload = {"verification_token": token, "shop_name": "Replay Shop"}

    first_response = client.post("/api/v1/auth/signup/complete", json=payload)
    second_response = client.post("/api/v1/auth/signup/complete", json=payload)

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json()["detail"] == "Verification link has already been used"

    with SessionLocal() as db:
        shop_count = db.scalar(select(func.count()).select_from(Shop))
        assert shop_count == 1


def test_signup_complete_expired_token_returns_unauthorized(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "email_verification_expires_minutes", -1)
    token = _start_signup(client, monkeypatch)

    response = client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": token, "shop_name": "Expired Shop"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired verification token"


def test_signup_complete_tampered_token_returns_unauthorized(
    client: TestClient, monkeypatch
) -> None:
    token = _start_signup(client, monkeypatch)
    replacement = "A" if token[-2] != "A" else "B"
    tampered_token = f"{token[:-2]}{replacement}{token[-1]}"

    response = client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": tampered_token, "shop_name": "Tampered Shop"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid or expired verification token"


def test_pending_signup_is_consumed_once_and_purged(
    client: TestClient, monkeypatch
) -> None:
    token = _start_signup(client, monkeypatch)
    complete_response = client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": token, "shop_name": "Cleanup Shop"},
    )
    assert complete_response.status_code == 200

    with SessionLocal() as db:
        pending_signup = db.scalar(select(PendingSignup))
        assert pending_signup is not None
        assert pending_signup.consumed_at is not None
        pending_signup.consumed_at = datetime.now(UTC) - timedelta(days=2)
        db.commit()

    _start_signup(client, monkeypatch, email="second-owner@alpha.com")

    with SessionLocal() as db:
        pending_count = db.scalar(select(func.count()).select_from(PendingSignup))
        assert pending_count == 1
