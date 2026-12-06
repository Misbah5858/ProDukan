from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text

from app.core.database import engine


def test_database_is_at_migration_head() -> None:
    script = ScriptDirectory.from_config(
        Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    )
    with engine.connect() as connection:
        version = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar()

    assert version == script.get_current_head()


def test_integrity_constraints_exist() -> None:
    with engine.connect() as connection:
        names = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conname IN ("
                    "'ck_users_role_valid', "
                    "'ck_refresh_tokens_token_hash_len', "
                    "'ck_inventory_items_price_nonnegative', "
                    "'ck_sales_orders_status_valid', "
                    "'ck_payroll_entries_net_formula'"
                    ")"
                )
            )
        }

    assert names == {
        "ck_users_role_valid",
        "ck_refresh_tokens_token_hash_len",
        "ck_inventory_items_price_nonnegative",
        "ck_sales_orders_status_valid",
        "ck_payroll_entries_net_formula",
    }


def test_tenant_foreign_keys_and_indexes_exist() -> None:
    with engine.connect() as connection:
        foreign_keys = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conname IN ("
                    "'users_shop_id_fkey', "
                    "'refresh_tokens_user_id_fkey', "
                    "'refresh_tokens_shop_id_fkey'"
                    ")"
                )
            )
        }
        indexes = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT indexname FROM pg_indexes "
                    "WHERE indexname IN ("
                    "'ix_users_shop_id', "
                    "'ix_inventory_items_shop_id', "
                    "'ix_refresh_tokens_family_id'"
                    ")"
                )
            )
        }

    assert foreign_keys == {
        "users_shop_id_fkey",
        "refresh_tokens_user_id_fkey",
        "refresh_tokens_shop_id_fkey",
    }
    assert indexes == {
        "ix_users_shop_id",
        "ix_inventory_items_shop_id",
        "ix_refresh_tokens_family_id",
    }
