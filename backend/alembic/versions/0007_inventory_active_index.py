"""inventory active filter index

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-06
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_inventory_items_shop_active",
        "inventory_items",
        ["shop_id", "is_active"],
    )


def downgrade() -> None:
    op.drop_index("ix_inventory_items_shop_active", table_name="inventory_items")
