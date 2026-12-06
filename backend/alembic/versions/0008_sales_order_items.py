"""sales order line items

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-06
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sales_order_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("order_id", sa.String(length=36), nullable=False),
        sa.Column("product_id", sa.String(length=36), nullable=False),
        sa.Column("product_name", sa.String(length=120), nullable=False),
        sa.Column("product_sku", sa.String(length=64), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price_paisa", sa.Integer(), nullable=False),
        sa.Column("line_total_paisa", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "quantity > 0", name="ck_sales_order_items_quantity_positive"
        ),
        sa.CheckConstraint(
            "unit_price_paisa >= 0",
            name="ck_sales_order_items_unit_price_nonnegative",
        ),
        sa.CheckConstraint(
            "line_total_paisa >= 0",
            name="ck_sales_order_items_line_total_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"], ["sales_orders.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["inventory_items.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_sales_order_items_shop_order",
        "sales_order_items",
        ["shop_id", "order_id"],
    )
    op.create_index(
        "ix_sales_order_items_shop_product",
        "sales_order_items",
        ["shop_id", "product_id"],
    )


def downgrade() -> None:
    op.drop_table("sales_order_items")
