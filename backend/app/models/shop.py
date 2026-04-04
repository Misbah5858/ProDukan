from uuid import uuid4

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(
        String(63), nullable=False, unique=True, index=True
    )
    address: Mapped[str | None] = mapped_column(String(200), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    users = relationship("User", back_populates="shop", cascade="all, delete-orphan")
    inventory_items = relationship(
        "InventoryItem", back_populates="shop", cascade="all, delete-orphan"
    )
    sales_orders = relationship(
        "SalesOrder", back_populates="shop", cascade="all, delete-orphan"
    )
    payroll_entries = relationship(
        "PayrollEntry", back_populates="shop", cascade="all, delete-orphan"
    )
    employees = relationship(
        "Employee", back_populates="shop", cascade="all, delete-orphan"
    )
    website_config = relationship(
        "ShopWebsite",
        back_populates="shop",
        cascade="all, delete-orphan",
        uselist=False,
    )
