from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.security import create_signup_verification_token, hash_password
from app.repositories.auth_repository import create_pending_signup


def verified_signup(
    client: TestClient,
    *,
    shop_slug: str,
    email: str,
    password: str = "TestPass123",
):
    with SessionLocal() as db:
        pending_signup = create_pending_signup(
            db,
            owner_name="Test Owner",
            email=email,
            password_hash=hash_password(password),
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        )
        db.commit()
        token = create_signup_verification_token(
            jti=pending_signup.id, email=pending_signup.email
        )

    response = client.post(
        "/api/v1/auth/signup/complete",
        json={"verification_token": token, "shop_name": shop_slug},
    )
    assert response.status_code == 200, response.text
    return response
