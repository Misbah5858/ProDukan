"""globally unique user email

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-06

ADR-0001: one account per email address, one shop per user. The unique index is
on lower(email) so case variants cannot create a second account. If duplicate
emails exist, index creation fails and the migration aborts; resolve duplicates
manually before retrying (see docs/adr/0001-email-uniqueness.md).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("uq_users_shop_email", "users", type_="unique")
    op.create_index(
        "uq_users_email_lower",
        "users",
        [sa.text("lower(email)")],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("uq_users_email_lower", table_name="users")
    op.create_unique_constraint(
        "uq_users_shop_email", "users", ["shop_id", "email"]
    )
