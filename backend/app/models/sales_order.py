from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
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


class SalesOrder(Base):
    __tablename__ = "sales_orders"

    __table_args__ = (
        CheckConstraint(
            "total_amount_paisa >= 0", name="ck_sales_orders_total_nonnegative"
        ),
        CheckConstraint(
            "status IN ('paid', 'pending', 'cancelled')",
            name="ck_sales_orders_status_valid",
        ),
        UniqueConstraint("shop_id", "order_code", name="uq_sales_orders_shop_code"),
        Index("ix_sales_orders_shop_id", "shop_id"),
        Index("ix_sales_orders_shop_status", "shop_id", "status"),
        Index("ix_sales_orders_shop_created", "shop_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    shop_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    order_code: Mapped[str] = mapped_column(String(40), nullable=False)
    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    payment_method: Mapped[str] = mapped_column(
        String(20), nullable=False, default="cash"
    )
    total_amount_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    shop = relationship("Shop", back_populates="sales_orders")
    items = relationship(
        "SalesOrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
