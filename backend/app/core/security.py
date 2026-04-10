import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import bcrypt
import jwt
from jwt import InvalidTokenError

from app.core.config import settings


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(
    *,
    user_id: str,
    shop_id: str,
    role: str,
    token_version: int,
    auth_method: str = "password",
) -> tuple[str, int]:
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.jwt_expires_minutes)
    payload = {
        "sub": user_id,
        "shop_id": shop_id,
        "role": role,
        "auth_method": auth_method,
        "ver": token_version,
        "jti": str(uuid4()),
        "exp": expires_at,
    }
    encoded_token = jwt.encode(
        payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
    )
    return encoded_token, settings.jwt_expires_minutes * 60


def decode_access_token(token: str) -> dict[str, str | int] | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        return None

    user_id = payload.get("sub")
    shop_id = payload.get("shop_id")
    role = payload.get("role")
    auth_method = payload.get("auth_method")
    token_version = payload.get("ver")

    if not isinstance(user_id, str) or not isinstance(shop_id, str):
        return None
    if not isinstance(token_version, int) or isinstance(token_version, bool):
        return None

    return {
        "sub": user_id,
        "shop_id": shop_id,
        "role": role if isinstance(role, str) else "",
        "auth_method": auth_method if isinstance(auth_method, str) else "password",
        "token_version": token_version,
    }


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_oauth_state(*, mode: str) -> str:
    expires_at = datetime.now(UTC) + timedelta(minutes=10)
    payload = {
        "mode": mode,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_oauth_state(token: str) -> dict[str, str] | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        return None

    mode = payload.get("mode")
    if not isinstance(mode, str):
        return None

    return {"mode": mode}


def create_signup_verification_token(*, jti: str, email: str) -> str:
    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.email_verification_expires_minutes
    )
    payload = {
        "purpose": "signup_verification",
        "jti": jti,
        "email": email,
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_signup_verification_token(token: str) -> dict[str, str] | None:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        return None

    if payload.get("purpose") != "signup_verification":
        return None

    jti = payload.get("jti")
    email = payload.get("email")

    if not isinstance(jti, str) or not jti:
        return None
    if not isinstance(email, str) or not email:
        return None

    return {"jti": jti, "email": email}
