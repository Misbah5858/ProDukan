"""integrity constraints and server defaults

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-06

Databases created before Alembic were built from raw SQL that omitted several
server defaults the ORM models declare. Adding them makes those databases match
a fresh `upgrade head` and keeps direct SQL inserts consistent.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULTS = [
    ("users", "is_active", sa.text("true")),
    ("inventory_items", "category", sa.text("'General'")),
    ("inventory_items", "stock_quantity", sa.text("0")),
    ("inventory_items", "reorder_level", sa.text("0")),
    ("inventory_items", "is_active", sa.text("true")),
    ("payroll_entries", "bonus_paisa", sa.text("0")),
    ("payroll_entries", "deductions_paisa", sa.text("0")),
    ("shop_websites", "is_published", sa.text("false")),
]


def upgrade() -> None:
    op.create_check_constraint(
        "ck_users_role_valid",
        "users",
        "role IN ('owner', 'manager', 'staff')",
    )
    op.create_check_constraint(
        "ck_refresh_tokens_token_hash_len",
        "refresh_tokens",
        "length(token_hash) = 64",
    )
    for table, column, value in DEFAULTS:
        op.alter_column(table, column, server_default=value)


def downgrade() -> None:
    for table, column, _ in reversed(DEFAULTS):
        op.alter_column(table, column, server_default=None)
    op.drop_constraint(
        "ck_refresh_tokens_token_hash_len",
        "refresh_tokens",
        type_="check",
    )
    op.drop_constraint("ck_users_role_valid", "users", type_="check")
