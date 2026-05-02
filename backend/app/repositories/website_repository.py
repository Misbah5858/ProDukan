from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.models.shop_website import ShopWebsite


def get_shop_website(db: Session, *, shop_id: str) -> ShopWebsite | None:
    statement: Select[tuple[ShopWebsite]] = select(ShopWebsite).where(
        ShopWebsite.shop_id == shop_id
    )
    return db.scalar(statement)


def create_shop_website(
    db: Session,
    *,
    shop_id: str,
    template_key: str,
    website_title: str,
    hero_title: str,
    hero_subtitle: str,
    about_text: str,
    contact_phone: str,
    contact_whatsapp: str | None,
    sections_json: str,
    primary_color: str,
    accent_color: str,
    is_published: bool,
) -> ShopWebsite:
    website = ShopWebsite(
        shop_id=shop_id,
        template_key=template_key,
        website_title=website_title,
        hero_title=hero_title,
        hero_subtitle=hero_subtitle,
        about_text=about_text,
        contact_phone=contact_phone,
        contact_whatsapp=contact_whatsapp,
        sections_json=sections_json,
        primary_color=primary_color,
        accent_color=accent_color,
        is_published=is_published,
    )
    db.add(website)
    db.flush()
    return website


def get_published_website_by_shop_id(
    db: Session,
    *,
    shop_id: str,
) -> ShopWebsite | None:
    statement: Select[tuple[ShopWebsite]] = select(ShopWebsite).where(
        ShopWebsite.shop_id == shop_id,
        ShopWebsite.is_published.is_(True),
    )
    return db.scalar(statement)
