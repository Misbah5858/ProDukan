from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class ShopWebsite(Base):
    __tablename__ = "shop_websites"

    __table_args__ = (
        CheckConstraint(
            "length(primary_color) = 7", name="ck_shop_websites_primary_color_len"
        ),
        CheckConstraint(
            "length(accent_color) = 7", name="ck_shop_websites_accent_color_len"
        ),
        UniqueConstraint("shop_id", name="uq_shop_websites_shop_id"),
        Index("ix_shop_websites_shop_id", "shop_id"),
        Index("ix_shop_websites_shop_updated", "shop_id", "updated_at"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid4())
    )
    shop_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("shops.id", ondelete="CASCADE"), nullable=False
    )
    template_key: Mapped[str] = mapped_column(String(40), nullable=False)
    website_title: Mapped[str] = mapped_column(String(140), nullable=False)
    hero_title: Mapped[str] = mapped_column(String(180), nullable=False)
    hero_subtitle: Mapped[str] = mapped_column(String(400), nullable=False)
    about_text: Mapped[str] = mapped_column(Text, nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    contact_whatsapp: Mapped[str] = mapped_column(String(30), nullable=True)
    sections_json: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="[]", default="[]"
    )
    primary_color: Mapped[str] = mapped_column(String(7), nullable=False)
    accent_color: Mapped[str] = mapped_column(String(7), nullable=False)
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    published_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    shop = relationship("Shop", back_populates="website_config")
