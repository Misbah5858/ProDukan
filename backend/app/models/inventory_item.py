from uuid import uuid4

from sqlalchemy import (
    Boolean,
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


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    __table_args__ = (
        CheckConstraint(
            "unit_price_paisa >= 0", name="ck_inventory_items_price_nonnegative"
        ),
        CheckConstraint(
            "stock_quantity >= 0", name="ck_inventory_items_stock_nonnegative"
        ),
        CheckConstraint(
            "reorder_level >= 0", name="ck_inventory_items_reorder_nonnegative"
        ),
        UniqueConstraint("shop_id", "sku", name="uq_inventory_items_shop_sku"),
        Index("ix_inventory_items_shop_id", "shop_id"),
        Index("ix_inventory_items_shop_category", "shop_id", "category"),
        Index("ix_inventory_items_shop_created", "shop_id", "created_at"),
        Index("ix_inventory_items_shop_active", "shop_id", "is_active"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    shop_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(
        String(80), nullable=False, default="General", server_default="General"
    )
    unit_price_paisa: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    reorder_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    shop = relationship("Shop", back_populates="inventory_items")
