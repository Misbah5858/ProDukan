"""remove unused tenant database provisioning column

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-06
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: Union[str, None] = "0012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("shops", "tenant_db_name")


def downgrade() -> None:
    op.add_column(
        "shops", sa.Column("tenant_db_name", sa.String(length=63), nullable=True)
    )
    op.create_index(
        "ix_shops_tenant_db_name", "shops", ["tenant_db_name"], unique=True
    )
