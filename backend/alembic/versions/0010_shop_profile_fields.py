"""shop profile fields

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-06
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: Union[str, None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("address", sa.String(200), nullable=True))
    op.add_column("shops", sa.Column("contact_email", sa.String(255), nullable=True))
    op.add_column("shops", sa.Column("contact_phone", sa.String(30), nullable=True))


def downgrade() -> None:
    op.drop_column("shops", "contact_phone")
    op.drop_column("shops", "contact_email")
    op.drop_column("shops", "address")
