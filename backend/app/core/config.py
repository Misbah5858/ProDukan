from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PLACEHOLDER_JWT_SECRETS = {
    "replace-me",
    "changeme",
    "change-me",
    "secret",
    "test-secret-key",
    "your-secret-key",
}


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "ProDukan API"
    app_port: int = 8000
    app_debug: bool = True

    api_v1_prefix: str = "/api/v1"

    main_database_url: str | None = None
    database_url: str = (
        "postgresql+psycopg://produkan_user:produkan_password@localhost:5432/produkan"
    )

    jwt_secret: str = "replace-me"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 15
    refresh_token_expires_days: int = 7
    auth_cookie_name: str = "produkan_session"
    refresh_cookie_name: str = "produkan_refresh"
    refresh_cookie_path: str = "/api/v1/auth"
    auth_cookie_secure: bool = False
    auth_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_cookie_domain: str | None = None
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:3000/auth/google/callback"
    frontend_app_url: str = "http://localhost:3000"
    resend_api_key: str = ""
    resend_from_email: str = "onboarding@resend.dev"
    email_verification_expires_minutes: int = 30
    cors_origins: list[str] = ["http://localhost:3000"]
    trusted_hosts: list[str] = [
        "localhost",
        "127.0.0.1",
        "testserver",
        "backend",
        "*.local",
    ]
    csrf_origin_check_enabled: bool = True
    rate_limit_enabled: bool = True
    rate_limit_login_ip_limit: int = 5
    rate_limit_login_ip_window_seconds: int = 60
    rate_limit_login_email_limit: int = 20
    rate_limit_login_email_window_seconds: int = 3600
    rate_limit_signup_ip_limit: int = 5
    rate_limit_signup_ip_window_seconds: int = 60
    rate_limit_signup_email_limit: int = 3
    rate_limit_signup_email_window_seconds: int = 3600
    rate_limit_complete_ip_limit: int = 10
    rate_limit_complete_ip_window_seconds: int = 60
    rate_limit_refresh_ip_limit: int = 10
    rate_limit_refresh_ip_window_seconds: int = 60
    rate_limit_google_ip_limit: int = 10
    rate_limit_google_ip_window_seconds: int = 60
    metrics_token: str = ""
    website_public_root_domain: str = "local"
    website_public_scheme: Literal["http", "https"] = "http"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        if (
            len(self.jwt_secret) < 32
            or self.jwt_secret.lower() in PLACEHOLDER_JWT_SECRETS
        ):
            raise ValueError(
                "JWT_SECRET must be at least 32 characters and must not be a placeholder"
            )
        if self.app_env not in {"development", "test"} and not self.auth_cookie_secure:
            raise ValueError(
                "AUTH_COOKIE_SECURE must be true outside development/test"
            )
        if "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS must not contain '*'")
        return self


settings = Settings()
