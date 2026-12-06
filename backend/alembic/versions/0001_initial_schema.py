"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-06

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "shops",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=63), nullable=False),
        sa.Column("tenant_db_name", sa.String(length=63), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_shops_slug", "shops", ["slug"], unique=True)
    op.create_index(
        "ix_shops_tenant_db_name", "shops", ["tenant_db_name"], unique=True
    )

    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shop_id", "email", name="uq_users_shop_email"),
    )
    op.create_index("ix_users_shop_id", "users", ["shop_id"], unique=False)
    op.create_index(
        "ix_users_shop_email", "users", ["shop_id", "email"], unique=False
    )

    op.create_table(
        "inventory_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column(
            "category",
            sa.String(length=80),
            server_default=sa.text("'General'"),
            nullable=False,
        ),
        sa.Column("unit_price_paisa", sa.Integer(), nullable=False),
        sa.Column(
            "stock_quantity",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "reorder_level",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "unit_price_paisa >= 0", name="ck_inventory_items_price_nonnegative"
        ),
        sa.CheckConstraint(
            "stock_quantity >= 0", name="ck_inventory_items_stock_nonnegative"
        ),
        sa.CheckConstraint(
            "reorder_level >= 0", name="ck_inventory_items_reorder_nonnegative"
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shop_id", "sku", name="uq_inventory_items_shop_sku"),
    )
    op.create_index(
        "ix_inventory_items_shop_id", "inventory_items", ["shop_id"], unique=False
    )
    op.create_index(
        "ix_inventory_items_shop_category",
        "inventory_items",
        ["shop_id", "category"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_items_shop_created",
        "inventory_items",
        ["shop_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "sales_orders",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("order_code", sa.String(length=40), nullable=False),
        sa.Column("customer_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("payment_method", sa.String(length=20), nullable=False),
        sa.Column("total_amount_paisa", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "total_amount_paisa >= 0", name="ck_sales_orders_total_nonnegative"
        ),
        sa.CheckConstraint(
            "status IN ('paid', 'pending', 'cancelled')",
            name="ck_sales_orders_status_valid",
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shop_id", "order_code", name="uq_sales_orders_shop_code"),
    )
    op.create_index("ix_sales_orders_shop_id", "sales_orders", ["shop_id"])
    op.create_index(
        "ix_sales_orders_shop_status", "sales_orders", ["shop_id", "status"]
    )
    op.create_index(
        "ix_sales_orders_shop_created", "sales_orders", ["shop_id", "created_at"]
    )

    op.create_table(
        "payroll_entries",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("employee_code", sa.String(length=40), nullable=False),
        sa.Column("employee_name", sa.String(length=120), nullable=False),
        sa.Column("role_title", sa.String(length=80), nullable=False),
        sa.Column("cycle_label", sa.String(length=7), nullable=False),
        sa.Column("payment_status", sa.String(length=20), nullable=False),
        sa.Column("payment_method", sa.String(length=20), nullable=False),
        sa.Column("gross_salary_paisa", sa.Integer(), nullable=False),
        sa.Column(
            "bonus_paisa",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "deductions_paisa",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("net_salary_paisa", sa.Integer(), nullable=False),
        sa.Column("payout_date", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "gross_salary_paisa >= 0", name="ck_payroll_entries_gross_nonnegative"
        ),
        sa.CheckConstraint(
            "bonus_paisa >= 0", name="ck_payroll_entries_bonus_nonnegative"
        ),
        sa.CheckConstraint(
            "deductions_paisa >= 0", name="ck_payroll_entries_deductions_nonnegative"
        ),
        sa.CheckConstraint(
            "net_salary_paisa >= 0", name="ck_payroll_entries_net_nonnegative"
        ),
        sa.CheckConstraint(
            "net_salary_paisa = gross_salary_paisa + bonus_paisa - deductions_paisa",
            name="ck_payroll_entries_net_formula",
        ),
        sa.CheckConstraint(
            "payment_status IN ('paid', 'scheduled', 'on_hold')",
            name="ck_payroll_entries_status_valid",
        ),
        sa.CheckConstraint(
            "payment_method IN ('bank_transfer', 'cash', 'wallet')",
            name="ck_payroll_entries_method_valid",
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "shop_id",
            "employee_code",
            "cycle_label",
            name="uq_payroll_entries_shop_cycle",
        ),
    )
    op.create_index("ix_payroll_entries_shop_id", "payroll_entries", ["shop_id"])
    op.create_index(
        "ix_payroll_entries_shop_status",
        "payroll_entries",
        ["shop_id", "payment_status"],
    )
    op.create_index(
        "ix_payroll_entries_shop_cycle",
        "payroll_entries",
        ["shop_id", "cycle_label"],
    )
    op.create_index(
        "ix_payroll_entries_shop_created",
        "payroll_entries",
        ["shop_id", "created_at"],
    )

    op.create_table(
        "shop_websites",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("template_key", sa.String(length=40), nullable=False),
        sa.Column("website_title", sa.String(length=140), nullable=False),
        sa.Column("hero_title", sa.String(length=180), nullable=False),
        sa.Column("hero_subtitle", sa.String(length=400), nullable=False),
        sa.Column("about_text", sa.Text(), nullable=False),
        sa.Column("contact_phone", sa.String(length=30), nullable=False),
        sa.Column("contact_whatsapp", sa.String(length=30), nullable=True),
        sa.Column(
            "sections_json",
            sa.Text(),
            server_default=sa.text("'[]'"),
            nullable=False,
        ),
        sa.Column("primary_color", sa.String(length=7), nullable=False),
        sa.Column("accent_color", sa.String(length=7), nullable=False),
        sa.Column(
            "is_published",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(primary_color) = 7", name="ck_shop_websites_primary_color_len"
        ),
        sa.CheckConstraint(
            "length(accent_color) = 7", name="ck_shop_websites_accent_color_len"
        ),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shop_id", name="uq_shop_websites_shop_id"),
    )
    op.create_index("ix_shop_websites_shop_id", "shop_websites", ["shop_id"])
    op.create_index(
        "ix_shop_websites_shop_updated", "shop_websites", ["shop_id", "updated_at"]
    )


def downgrade() -> None:
    op.drop_table("shop_websites")
    op.drop_table("payroll_entries")
    op.drop_table("sales_orders")
    op.drop_table("inventory_items")
    op.drop_table("users")
    op.drop_table("shops")
