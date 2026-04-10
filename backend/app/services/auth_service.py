import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from urllib.parse import quote, urlencode
from uuid import uuid4

import httpx
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event, record_failed_audit_event
from app.core.security import (
    create_access_token,
    create_oauth_state,
    create_signup_verification_token,
    decode_access_token,
    decode_oauth_state,
    decode_signup_verification_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.config import settings
from app.repositories.auth_repository import (
    bump_user_token_version,
    consume_pending_signup,
    create_owner_user,
    create_pending_signup,
    create_refresh_token,
    create_shop,
    delete_pending_signup,
    get_pending_signup,
    get_refresh_token_by_hash,
    get_shop_by_id,
    get_shop_by_slug,
    get_user_by_email,
    get_user_by_id_and_shop,
    get_user_by_shop_and_email,
    purge_expired_refresh_tokens,
    purge_stale_pending_signups,
    revoke_all_refresh_tokens,
    revoke_refresh_family,
    rotate_refresh_token,
)
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    GoogleLoginRequest,
    GoogleSignupRequest,
    LoginRequest,
    SignupCompleteRequest,
    SignupStartRequest,
    SignupStartResponse,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.services.email_service import send_verification_email


@dataclass(frozen=True)
class IssuedSession:
    access_token: str
    access_expires_in: int
    refresh_token: str
    refresh_expires_in: int


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_profile_response(user) -> UserProfileResponse:
        return UserProfileResponse(
            id=user.id,
            shop_id=user.shop_id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            phone=user.phone,
            bio=user.bio,
            is_active=user.is_active,
            email_verified=user.email_verified_at is not None,
        )

    def get_profile(self, *, user_id: str, shop_id: str) -> UserProfileResponse:
        user = get_user_by_id_and_shop(self.db, user_id, shop_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User was not found",
            )
        return self._to_profile_response(user)

    def update_profile(
        self,
        *,
        user_id: str,
        shop_id: str,
        payload: UserProfileUpdateRequest,
    ) -> UserProfileResponse:
        user = get_user_by_id_and_shop(self.db, user_id, shop_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User was not found",
            )

        user.full_name = payload.full_name
        user.phone = payload.phone
        user.bio = payload.bio
        record_audit_event(
            self.db,
            event_type="auth.profile_update",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=user_id,
            metadata={"fields": ["full_name", "phone", "bio"]},
        )
        self.db.commit()
        self.db.refresh(user)
        return self._to_profile_response(user)

    @staticmethod
    def _build_auth_response(
        *,
        shop_id: str,
        shop_name: str,
        shop_slug: str,
        user,
        auth_method: str = "password",
    ) -> AuthResponse:
        return AuthResponse(
            shop={
                "id": shop_id,
                "name": shop_name,
                "slug": shop_slug,
            },
            user={
                "id": user.id,
                "shop_id": user.shop_id,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
            },
            auth_method=auth_method,
        )

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    def _issue_session(
        self, user, *, auth_method: str = "password", family_id: str | None = None
    ) -> IssuedSession:
        access_token, access_expires_in = create_access_token(
            user_id=user.id,
            shop_id=user.shop_id,
            role=user.role,
            token_version=user.token_version,
            auth_method=auth_method,
        )
        refresh_token = generate_refresh_token()
        create_refresh_token(
            self.db,
            user_id=user.id,
            shop_id=user.shop_id,
            family_id=family_id or str(uuid4()),
            token_hash=hash_refresh_token(refresh_token),
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.refresh_token_expires_days),
            auth_method=auth_method,
        )
        return IssuedSession(
            access_token=access_token,
            access_expires_in=access_expires_in,
            refresh_token=refresh_token,
            refresh_expires_in=settings.refresh_token_expires_days * 24 * 60 * 60,
        )

    @staticmethod
    def _slugify_shop_name(shop_name: str) -> str:
        normalized_slug = re.sub(r"[^a-z0-9]+", "-", shop_name.strip().lower())
        compact_slug = normalized_slug.strip("-")[:63].strip("-")
        return compact_slug or "shop"

    def _build_unique_shop_slug(self, shop_name: str) -> str:
        base_slug = self._slugify_shop_name(shop_name)
        if not get_shop_by_slug(self.db, base_slug):
            return base_slug

        for suffix_counter in range(2, 1000):
            suffix = f"-{suffix_counter}"
            prefix_limit = max(1, 63 - len(suffix))
            candidate_slug = f"{base_slug[:prefix_limit]}{suffix}".strip("-")
            if not get_shop_by_slug(self.db, candidate_slug):
                return candidate_slug

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to generate unique shop slug",
        )

    @staticmethod
    def _validate_google_config() -> None:
        if (
            not settings.google_client_id
            or not settings.google_client_secret
            or not settings.google_redirect_uri
        ):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Google auth is not configured",
            )

    @staticmethod
    def _validate_oauth_state(*, state: str, expected_mode: str) -> None:
        state_payload = decode_oauth_state(state)
        if not state_payload or state_payload["mode"] != expected_mode:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid OAuth state",
            )

    @staticmethod
    def _exchange_google_code(code: str) -> tuple[str, str]:
        AuthService._validate_google_config()

        try:
            token_response = httpx.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.google_client_id,
                    "client_secret": settings.google_client_secret,
                    "redirect_uri": settings.google_redirect_uri,
                    "grant_type": "authorization_code",
                },
                timeout=10,
            )
        except httpx.HTTPError as error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to reach Google auth service",
            ) from error

        if token_response.status_code != status.HTTP_200_OK:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google authorization failed",
            )

        token_payload = token_response.json()
        access_token = token_payload.get("access_token")
        if not isinstance(access_token, str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google authorization failed",
            )

        try:
            user_info_response = httpx.get(
                "https://openidconnect.googleapis.com/v1/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=10,
            )
        except httpx.HTTPError as error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to fetch Google profile",
            ) from error

        if user_info_response.status_code != status.HTTP_200_OK:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to validate Google profile",
            )

        user_info = user_info_response.json()
        email = user_info.get("email")
        email_verified = user_info.get("email_verified")
        full_name = user_info.get("name")

        if not isinstance(email, str) or email_verified is not True:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google email is not verified",
            )

        normalized_email = email.strip().lower()
        normalized_name = (
            full_name.strip()
            if isinstance(full_name, str) and full_name.strip()
            else normalized_email.split("@")[0]
        )

        return normalized_email, normalized_name

    def _build_google_auth_url(self, *, mode: str) -> str:
        if mode not in {"login", "signup"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported auth mode",
            )

        self._validate_google_config()
        state = create_oauth_state(mode=mode)
        query = urlencode(
            {
                "client_id": settings.google_client_id,
                "redirect_uri": settings.google_redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "prompt": "select_account",
            }
        )

        return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"

    def google_login_url(self) -> str:
        return self._build_google_auth_url(mode="login")

    def google_signup_url(self) -> str:
        return self._build_google_auth_url(mode="signup")

    def signup_start(self, payload: SignupStartRequest) -> SignupStartResponse:
        if get_user_by_email(self.db, str(payload.email)):
            record_failed_audit_event(
                event_type="auth.signup_start",
                outcome="failed",
                shop_id=None,
                actor_user_id=None,
                metadata={"reason": "email_taken", "email": str(payload.email)},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        purge_stale_pending_signups(self.db)
        pending_signup = create_pending_signup(
            self.db,
            owner_name=payload.owner_name,
            email=str(payload.email),
            password_hash=hash_password(payload.password),
            expires_at=datetime.now(UTC)
            + timedelta(minutes=settings.email_verification_expires_minutes),
        )
        self.db.commit()

        verification_token = create_signup_verification_token(
            jti=pending_signup.id,
            email=pending_signup.email,
        )
        verification_link = (
            f"{settings.frontend_app_url.rstrip('/')}"
            f"/signup/verify?token={quote(verification_token, safe='')}"
        )

        try:
            send_verification_email(
                recipient_email=str(payload.email),
                verification_link=verification_link,
            )
        except HTTPException:
            delete_pending_signup(self.db, pending_signup.id)
            self.db.commit()
            record_failed_audit_event(
                event_type="auth.signup_start",
                outcome="failed",
                shop_id=None,
                actor_user_id=None,
                metadata={"email": str(payload.email)},
            )
            raise

        record_audit_event(
            self.db,
            event_type="auth.signup_start",
            outcome="success",
            shop_id=None,
            actor_user_id=None,
            metadata={"email": str(payload.email)},
        )
        self.db.commit()

        return SignupStartResponse(
            message="Verification email sent. Please verify and continue setup.",
        )

    @staticmethod
    def _is_expired(expires_at: datetime) -> bool:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        return expires_at <= datetime.now(UTC)

    def signup_complete(
        self, payload: SignupCompleteRequest
    ) -> tuple[AuthResponse, IssuedSession]:
        token_claims = decode_signup_verification_token(payload.verification_token)
        if not token_claims:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired verification token",
            )

        pending_signup = get_pending_signup(self.db, token_claims["jti"])
        if not pending_signup or pending_signup.email != token_claims["email"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired verification token",
            )

        if pending_signup.consumed_at is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Verification link has already been used",
            )

        if self._is_expired(pending_signup.expires_at):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired verification token",
            )

        if not consume_pending_signup(self.db, pending_signup.id):
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Verification link has already been used",
            )

        shop_slug = self._build_unique_shop_slug(payload.shop_name)

        try:
            shop = create_shop(
                self.db,
                name=payload.shop_name,
                slug=shop_slug,
            )
            user = create_owner_user(
                self.db,
                shop_id=shop.id,
                full_name=pending_signup.owner_name,
                email=pending_signup.email,
                password_hash=pending_signup.password_hash,
            )
            self.db.commit()
            self.db.refresh(shop)
            self.db.refresh(user)
        except IntegrityError as error:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Unable to create account with provided information",
            ) from error

        session = self._issue_session(user, auth_method="password")
        record_audit_event(
            self.db,
            event_type="auth.signup_complete",
            outcome="success",
            shop_id=shop.id,
            actor_user_id=user.id,
            metadata={"email": user.email},
        )
        self.db.commit()

        auth_response = self._build_auth_response(
            shop_id=shop.id,
            shop_name=shop.name,
            shop_slug=shop.slug,
            user=user,
            auth_method="password",
        )

        return auth_response, session

    def login(self, payload: LoginRequest) -> tuple[AuthResponse, IssuedSession]:
        shop = get_shop_by_slug(self.db, payload.shop_slug)
        if not shop:
            record_failed_audit_event(
                event_type="auth.login",
                outcome="failed",
                shop_id=None,
                actor_user_id=None,
                metadata={"reason": "shop_not_found", "email": str(payload.email)},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        user = get_user_by_shop_and_email(self.db, shop.id, str(payload.email))
        if not user or not verify_password(payload.password, user.password_hash):
            record_failed_audit_event(
                event_type="auth.login",
                outcome="failed",
                shop_id=shop.id,
                actor_user_id=user.id if user else None,
                metadata={"reason": "invalid_credentials", "email": str(payload.email)},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        if not user.is_active:
            record_failed_audit_event(
                event_type="auth.login",
                outcome="failed",
                shop_id=shop.id,
                actor_user_id=user.id,
                metadata={"reason": "inactive_user", "email": user.email},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        session = self._issue_session(user, auth_method="password")
        record_audit_event(
            self.db,
            event_type="auth.login",
            outcome="success",
            shop_id=shop.id,
            actor_user_id=user.id,
            metadata={"email": user.email},
        )
        self.db.commit()

        auth_response = self._build_auth_response(
            shop_id=shop.id,
            shop_name=shop.name,
            shop_slug=shop.slug,
            user=user,
            auth_method="password",
        )

        return auth_response, session

    def google_login(
        self, payload: GoogleLoginRequest
    ) -> tuple[AuthResponse, IssuedSession]:
        self._validate_oauth_state(state=payload.state, expected_mode="login")
        email, _ = self._exchange_google_code(payload.code)

        shop = get_shop_by_slug(self.db, payload.shop_slug)
        if not shop:
            record_failed_audit_event(
                event_type="auth.google_login",
                outcome="failed",
                shop_id=None,
                actor_user_id=None,
                metadata={"reason": "shop_not_found", "email": email},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        user = get_user_by_shop_and_email(self.db, shop.id, email)
        if not user:
            record_failed_audit_event(
                event_type="auth.google_login",
                outcome="failed",
                shop_id=shop.id,
                actor_user_id=None,
                metadata={"reason": "user_not_found", "email": email},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No account found for this Google email in the selected shop",
            )

        if not user.is_active:
            record_failed_audit_event(
                event_type="auth.google_login",
                outcome="failed",
                shop_id=shop.id,
                actor_user_id=user.id,
                metadata={"reason": "inactive_user", "email": user.email},
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        session = self._issue_session(user, auth_method="google")
        record_audit_event(
            self.db,
            event_type="auth.google_login",
            outcome="success",
            shop_id=shop.id,
            actor_user_id=user.id,
            metadata={"email": user.email},
        )
        self.db.commit()

        auth_response = self._build_auth_response(
            shop_id=shop.id,
            shop_name=shop.name,
            shop_slug=shop.slug,
            user=user,
            auth_method="google",
        )

        return auth_response, session

    def google_signup(
        self, payload: GoogleSignupRequest
    ) -> tuple[AuthResponse, IssuedSession]:
        self._validate_oauth_state(state=payload.state, expected_mode="signup")

        email, google_name = self._exchange_google_code(payload.code)

        if get_user_by_email(self.db, email):
            record_failed_audit_event(
                event_type="auth.google_signup",
                outcome="failed",
                shop_id=None,
                actor_user_id=None,
                metadata={"reason": "email_taken", "email": email},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Sign in instead.",
            )

        owner_name = google_name
        shop_slug = self._build_unique_shop_slug(payload.shop_name)

        try:
            shop = create_shop(
                self.db,
                name=payload.shop_name,
                slug=shop_slug,
            )
            user = create_owner_user(
                self.db,
                shop_id=shop.id,
                full_name=owner_name,
                email=email,
                password_hash=hash_password(token_urlsafe(24)),
            )
            self.db.commit()
            self.db.refresh(shop)
            self.db.refresh(user)
        except IntegrityError as error:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Unable to create account with provided information",
            ) from error

        session = self._issue_session(user, auth_method="google")
        record_audit_event(
            self.db,
            event_type="auth.google_signup",
            outcome="success",
            shop_id=shop.id,
            actor_user_id=user.id,
            metadata={"email": user.email},
        )
        self.db.commit()

        auth_response = self._build_auth_response(
            shop_id=shop.id,
            shop_name=shop.name,
            shop_slug=shop.slug,
            user=user,
            auth_method="google",
        )

        return auth_response, session

    def refresh(self, refresh_token: str) -> tuple[AuthResponse, IssuedSession]:
        purge_expired_refresh_tokens(self.db)
        record = get_refresh_token_by_hash(
            self.db, hash_refresh_token(refresh_token)
        )
        if not record:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        now = datetime.now(UTC)
        if record.revoked_at is not None or self._as_utc(record.expires_at) <= now:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        if record.rotated_at is not None:
            revoke_refresh_family(self.db, record.family_id)
            self.db.commit()
            record_failed_audit_event(
                event_type="auth.refresh_reuse",
                outcome="failed",
                shop_id=record.shop_id,
                actor_user_id=record.user_id,
                metadata={},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected",
            )

        user = get_user_by_id_and_shop(self.db, record.user_id, record.shop_id)
        shop = get_shop_by_id(self.db, record.shop_id)
        if not user or not shop or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        new_refresh_token = generate_refresh_token()
        new_record = create_refresh_token(
            self.db,
            user_id=user.id,
            shop_id=user.shop_id,
            family_id=record.family_id,
            token_hash=hash_refresh_token(new_refresh_token),
            expires_at=now + timedelta(days=settings.refresh_token_expires_days),
            auth_method=record.auth_method,
        )

        if not rotate_refresh_token(
            self.db, record.id, replaced_by_id=new_record.id
        ):
            self.db.rollback()
            revoke_refresh_family(self.db, record.family_id)
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token reuse detected",
            )

        access_token, access_expires_in = create_access_token(
            user_id=user.id,
            shop_id=user.shop_id,
            role=user.role,
            token_version=user.token_version,
            auth_method=record.auth_method,
        )
        session = IssuedSession(
            access_token=access_token,
            access_expires_in=access_expires_in,
            refresh_token=new_refresh_token,
            refresh_expires_in=settings.refresh_token_expires_days * 24 * 60 * 60,
        )
        record_audit_event(
            self.db,
            event_type="auth.refresh",
            outcome="success",
            shop_id=shop.id,
            actor_user_id=user.id,
            metadata={},
        )
        self.db.commit()

        return (
            self._build_auth_response(
                shop_id=shop.id,
                shop_name=shop.name,
                shop_slug=shop.slug,
                user=user,
                auth_method=record.auth_method,
            ),
            session,
        )

    def logout(
        self, *, access_token: str | None, refresh_token: str | None
    ) -> None:
        claims = decode_access_token(access_token) if access_token else None
        user_id = claims["sub"] if claims else None

        if refresh_token:
            record = get_refresh_token_by_hash(
                self.db, hash_refresh_token(refresh_token)
            )
            if record:
                user_id = record.user_id
                revoke_refresh_family(self.db, record.family_id)

        if user_id:
            revoke_all_refresh_tokens(self.db, user_id)
            bump_user_token_version(self.db, user_id)
            record_audit_event(
                self.db,
                event_type="auth.logout",
                outcome="success",
                shop_id=claims["shop_id"] if claims else None,
                actor_user_id=user_id,
                metadata={},
            )
            self.db.commit()

    def change_password(
        self,
        *,
        user_id: str,
        shop_id: str,
        payload: ChangePasswordRequest,
    ) -> IssuedSession:
        user = get_user_by_id_and_shop(self.db, user_id, shop_id)
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        if not verify_password(payload.current_password, user.password_hash):
            record_failed_audit_event(
                event_type="auth.password_change",
                outcome="failed",
                shop_id=shop_id,
                actor_user_id=user_id,
                metadata={"reason": "invalid_current_password"},
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Current password is incorrect",
            )

        user.password_hash = hash_password(payload.new_password)
        user.token_version += 1
        revoke_all_refresh_tokens(self.db, user.id)
        session = self._issue_session(user, auth_method="password")
        record_audit_event(
            self.db,
            event_type="auth.password_change",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=user_id,
            metadata={},
        )
        self.db.commit()

        return session

    def current_session(self, token: str) -> AuthResponse:
        claims = decode_access_token(token)
        if not claims:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        shop = get_shop_by_id(self.db, claims["shop_id"])
        user = get_user_by_id_and_shop(self.db, claims["sub"], claims["shop_id"])
        if not shop or not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        if claims["token_version"] != user.token_version:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized",
            )

        return self._build_auth_response(
            shop_id=shop.id,
            shop_name=shop.name,
            shop_slug=shop.slug,
            user=user,
            auth_method=claims.get("auth_method", "password"),
        )
