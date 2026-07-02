import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _read_env_value(key: str) -> str | None:
    env_path = BACKEND_ROOT / ".env"
    if not env_path.exists():
        return None
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return None


def _test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return explicit

    source = os.environ.get("DATABASE_URL") or _read_env_value("DATABASE_URL")
    if not source:
        source = (
            "postgresql+psycopg://produkan_user:produkan_password"
            "@localhost:5433/produkan"
        )

    parsed = urlsplit(source)
    return urlunsplit((parsed.scheme, parsed.netloc, "/produkan_test", "", ""))


os.environ.setdefault("APP_ENV", "test")
os.environ["JWT_EXPIRES_MINUTES"] = "15"
os.environ.setdefault("JWT_SECRET", "test-secret-key-0123456789abcdef")
os.environ.setdefault("FRONTEND_APP_URL", "http://localhost:3000")
os.environ.setdefault("RESEND_API_KEY", "test-resend-key")
os.environ["DATABASE_URL"] = _test_database_url()

from app.core.database import engine  # noqa: E402
from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.main import app  # noqa: E402


def _ensure_test_database() -> None:
    url = make_url(os.environ["DATABASE_URL"])
    admin_engine = create_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    try:
        with admin_engine.connect() as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": url.database},
            ).scalar()
            if not exists:
                connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    finally:
        admin_engine.dispose()


def _run_migrations() -> None:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    command.upgrade(config, "head")


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    _ensure_test_database()
    _run_migrations()
    yield


@pytest.fixture(autouse=True)
def reset_database(prepare_database):
    reset_rate_limits()
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE TABLE audit_events, refresh_tokens, pending_signups, payroll_entries, "
                "sales_orders, inventory_items, shop_websites, users, shops "
                "RESTART IDENTITY CASCADE"
            )
        )
    yield
    reset_rate_limits()


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
