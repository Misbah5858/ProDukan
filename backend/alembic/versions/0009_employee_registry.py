"""employee registry and payroll periods

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-06

Existing payroll rows are backfilled: one employee per (shop_id, employee_code)
using the earliest row's name and role, then period_start/period_end derived from
the YYYY-MM cycle label. The old columns are dropped only after the backfill.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "employees",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("shop_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("role_title", sa.String(length=80), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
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
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("shop_id", "code", name="uq_employees_shop_code"),
    )
    op.create_index("ix_employees_shop_id", "employees", ["shop_id"])
    op.create_index(
        "ix_employees_shop_active", "employees", ["shop_id", "is_active"]
    )

    op.execute(
        """
        INSERT INTO employees (id, shop_id, code, name, role_title, is_active)
        SELECT DISTINCT ON (shop_id, employee_code)
            md5(shop_id || ':' || employee_code),
            shop_id,
            employee_code,
            employee_name,
            role_title,
            true
        FROM payroll_entries
        ORDER BY shop_id, employee_code, created_at
        """
    )

    op.add_column("payroll_entries", sa.Column("employee_id", sa.String(36)))
    op.add_column("payroll_entries", sa.Column("period_start", sa.Date()))
    op.add_column("payroll_entries", sa.Column("period_end", sa.Date()))

    op.execute(
        """
        UPDATE payroll_entries AS pe
        SET employee_id = md5(pe.shop_id || ':' || pe.employee_code),
            period_start = (pe.cycle_label || '-01')::date,
            period_end = ((pe.cycle_label || '-01')::date
                + interval '1 month' - interval '1 day')::date
        """
    )

    op.alter_column("payroll_entries", "employee_id", nullable=False)
    op.alter_column("payroll_entries", "period_start", nullable=False)
    op.alter_column("payroll_entries", "period_end", nullable=False)

    op.drop_constraint(
        "uq_payroll_entries_shop_cycle", "payroll_entries", type_="unique"
    )
    op.drop_index("ix_payroll_entries_shop_cycle", table_name="payroll_entries")
    op.drop_column("payroll_entries", "employee_code")
    op.drop_column("payroll_entries", "employee_name")
    op.drop_column("payroll_entries", "role_title")
    op.drop_column("payroll_entries", "cycle_label")

    op.create_foreign_key(
        "payroll_entries_employee_id_fkey",
        "payroll_entries",
        "employees",
        ["employee_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_check_constraint(
        "ck_payroll_entries_period_order",
        "payroll_entries",
        "period_end >= period_start",
    )
    op.create_unique_constraint(
        "uq_payroll_entries_shop_employee_period",
        "payroll_entries",
        ["shop_id", "employee_id", "period_start"],
    )
    op.create_index(
        "ix_payroll_entries_shop_employee_period",
        "payroll_entries",
        ["shop_id", "employee_id", "period_start"],
    )
    op.create_index(
        "ix_payroll_entries_shop_period",
        "payroll_entries",
        ["shop_id", "period_start"],
    )


def downgrade() -> None:
    op.drop_index("ix_payroll_entries_shop_period", table_name="payroll_entries")
    op.drop_index(
        "ix_payroll_entries_shop_employee_period", table_name="payroll_entries"
    )
    op.drop_constraint(
        "uq_payroll_entries_shop_employee_period",
        "payroll_entries",
        type_="unique",
    )
    op.drop_constraint(
        "ck_payroll_entries_period_order", "payroll_entries", type_="check"
    )
    op.drop_constraint(
        "payroll_entries_employee_id_fkey",
        "payroll_entries",
        type_="foreignkey",
    )

    op.add_column(
        "payroll_entries", sa.Column("employee_code", sa.String(40))
    )
    op.add_column(
        "payroll_entries", sa.Column("employee_name", sa.String(120))
    )
    op.add_column("payroll_entries", sa.Column("role_title", sa.String(80)))
    op.add_column("payroll_entries", sa.Column("cycle_label", sa.String(7)))

    op.execute(
        """
        UPDATE payroll_entries AS pe
        SET employee_code = e.code,
            employee_name = e.name,
            role_title = e.role_title,
            cycle_label = to_char(pe.period_start, 'YYYY-MM')
        FROM employees AS e
        WHERE e.id = pe.employee_id
        """
    )

    op.alter_column("payroll_entries", "employee_code", nullable=False)
    op.alter_column("payroll_entries", "employee_name", nullable=False)
    op.alter_column("payroll_entries", "role_title", nullable=False)
    op.alter_column("payroll_entries", "cycle_label", nullable=False)

    op.drop_column("payroll_entries", "employee_id")
    op.drop_column("payroll_entries", "period_start")
    op.drop_column("payroll_entries", "period_end")

    op.create_unique_constraint(
        "uq_payroll_entries_shop_cycle",
        "payroll_entries",
        ["shop_id", "employee_code", "cycle_label"],
    )
    op.create_index(
        "ix_payroll_entries_shop_cycle",
        "payroll_entries",
        ["shop_id", "cycle_label"],
    )
    op.drop_table("employees")
