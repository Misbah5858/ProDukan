from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class PayrollEntry(Base):
    __tablename__ = "payroll_entries"

    __table_args__ = (
        CheckConstraint(
            "gross_salary_paisa >= 0", name="ck_payroll_entries_gross_nonnegative"
        ),
        CheckConstraint(
            "bonus_paisa >= 0", name="ck_payroll_entries_bonus_nonnegative"
        ),
        CheckConstraint(
            "deductions_paisa >= 0", name="ck_payroll_entries_deductions_nonnegative"
        ),
        CheckConstraint(
            "net_salary_paisa >= 0", name="ck_payroll_entries_net_nonnegative"
        ),
        CheckConstraint(
            "net_salary_paisa = gross_salary_paisa + bonus_paisa - deductions_paisa",
            name="ck_payroll_entries_net_formula",
        ),
        CheckConstraint(
            "period_end >= period_start", name="ck_payroll_entries_period_order"
        ),
        CheckConstraint(
            "payment_status IN ('paid', 'scheduled', 'on_hold')",
            name="ck_payroll_entries_status_valid",
        ),
        CheckConstraint(
            "payment_method IN ('bank_transfer', 'cash', 'wallet')",
            name="ck_payroll_entries_method_valid",
        ),
        UniqueConstraint(
            "shop_id",
            "employee_id",
            "period_start",
            name="uq_payroll_entries_shop_employee_period",
        ),
        Index("ix_payroll_entries_shop_id", "shop_id"),
        Index("ix_payroll_entries_shop_status", "shop_id", "payment_status"),
        Index(
            "ix_payroll_entries_shop_employee_period",
            "shop_id",
            "employee_id",
            "period_start",
        ),
        Index("ix_payroll_entries_shop_period", "shop_id", "period_start"),
        Index("ix_payroll_entries_shop_created", "shop_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    shop_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    employee_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False
    )
    period_start: Mapped[Date] = mapped_column(Date, nullable=False)
    period_end: Mapped[Date] = mapped_column(Date, nullable=False)
    payment_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="scheduled"
    )
    payment_method: Mapped[str] = mapped_column(
        String(20), nullable=False, default="bank_transfer"
    )
    gross_salary_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    bonus_paisa: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    deductions_paisa: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    net_salary_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    payout_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    shop = relationship("Shop", back_populates="payroll_entries")
    employee = relationship("Employee", back_populates="payroll_entries", lazy="joined")
