import json
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.config import settings
from app.repositories.auth_repository import get_shop_by_slug
from app.repositories.website_repository import (
    create_shop_website,
    get_published_website_by_shop_id,
    get_shop_website,
)
from app.schemas.website import (
    WebsiteConfigResponse,
    WebsiteConfigUpdateRequest,
    WebsiteSectionBlock,
    WebsiteTemplateSummary,
    WebsiteTemplatesResponse,
)


class WebsiteService:
    TEMPLATE_LIBRARY: dict[str, dict[str, Any]] = {
        "clean-minimal": {
            "name": "Clean Minimal",
            "description": "A simple conversion-first storefront with strong readability.",
            "preview_tagline": "Simple layout for daily essentials and grocery shops.",
            "website_title": "{shop_name}",
            "hero_title": "Welcome to {shop_name}",
            "hero_subtitle": "Fresh products, trusted prices, and quick service for your neighborhood.",
            "about_text": "{shop_name} serves local families with reliable products, fair prices, and friendly service every day.",
            "primary_color": "#111111",
            "accent_color": "#f5f4ef",
            "sections": [
                {
                    "id": "featured-products",
                    "type": "products",
                    "title": "Featured Products",
                    "subtitle": "Top picks from {shop_name}",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "product_names": [
                        "Daily essentials",
                        "Fresh arrivals",
                        "Best value bundles",
                    ],
                },
                {
                    "id": "weekly-offer",
                    "type": "cta",
                    "title": "This Week's Offer",
                    "subtitle": "Save more on recurring purchases",
                    "content": "Call or WhatsApp us now and ask about this week's package deals.",
                    "cta_label": "Contact Store",
                    "cta_href": "tel:+92-300-0000000",
                    "product_names": [],
                },
                {
                    "id": "storefront-banner",
                    "type": "image",
                    "title": "Visit Our Store",
                    "subtitle": "A quick view of our main display",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "image_url": "https://images.unsplash.com/photo-1556740714-a8395b3bf30f?auto=format&fit=crop&w=1200&q=80",
                    "image_alt": "Storefront shelves with daily essentials",
                    "product_names": [],
                },
            ],
        },
        "bold-modern": {
            "name": "Bold Modern",
            "description": "A high-contrast style for fast-moving brands and electronics stores.",
            "preview_tagline": "Bold sections and punchy headings for offers and launches.",
            "website_title": "{shop_name} Store",
            "hero_title": "Shop smarter at {shop_name}",
            "hero_subtitle": "Discover trusted products and latest arrivals with smooth service.",
            "about_text": "At {shop_name}, we combine product quality with practical customer support so buyers return with confidence.",
            "primary_color": "#0b0b0b",
            "accent_color": "#f1c40f",
            "sections": [
                {
                    "id": "new-launches",
                    "type": "products",
                    "title": "New Launches",
                    "subtitle": "What's hot at {shop_name}",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "product_names": [
                        "Latest arrivals",
                        "Best sellers",
                        "Limited stock deals",
                    ],
                },
                {
                    "id": "quick-order",
                    "type": "cta",
                    "title": "Need a Quick Order?",
                    "subtitle": None,
                    "content": "Share your list on WhatsApp and we will confirm availability instantly.",
                    "cta_label": "Chat on WhatsApp",
                    "cta_href": "https://wa.me/923000000000",
                    "product_names": [],
                },
                {
                    "id": "hero-display",
                    "type": "image",
                    "title": "Featured Display",
                    "subtitle": "See what is trending now",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "image_url": "https://images.unsplash.com/photo-1604719312566-8912e9c8a213?auto=format&fit=crop&w=1200&q=80",
                    "image_alt": "Modern product display with featured items",
                    "product_names": [],
                },
            ],
        },
        "warm-local": {
            "name": "Warm Local",
            "description": "A friendly tone designed for boutiques, bakeries, and local services.",
            "preview_tagline": "Soft styling that highlights story, trust, and community.",
            "website_title": "{shop_name}",
            "hero_title": "Local favorites from {shop_name}",
            "hero_subtitle": "Handpicked quality, thoughtful service, and easy ordering for your neighborhood.",
            "about_text": "{shop_name} is built around local trust: better products, transparent pricing, and service that feels personal.",
            "primary_color": "#2f2a24",
            "accent_color": "#d9bfa3",
            "sections": [
                {
                    "id": "community-favorites",
                    "type": "products",
                    "title": "Community Favorites",
                    "subtitle": "Most loved picks",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "product_names": [
                        "Neighborhood bestsellers",
                        "Fresh local picks",
                        "Seasonal specials",
                    ],
                },
                {
                    "id": "shop-story",
                    "type": "text",
                    "title": "Our Story",
                    "subtitle": None,
                    "content": "{shop_name} focuses on local trust, practical pricing, and service that keeps customers coming back.",
                    "cta_label": None,
                    "cta_href": None,
                    "product_names": [],
                },
                {
                    "id": "community-corner",
                    "type": "image",
                    "title": "Community Corner",
                    "subtitle": "Serving local families every day",
                    "content": None,
                    "cta_label": None,
                    "cta_href": None,
                    "image_url": "https://images.unsplash.com/photo-1514996937319-344454492b37?auto=format&fit=crop&w=1200&q=80",
                    "image_alt": "Friendly neighborhood store entrance",
                    "product_names": [],
                },
            ],
        },
    }

    def __init__(self, db: Session):
        self.db = db

    @classmethod
    def list_templates(cls) -> WebsiteTemplatesResponse:
        items = [
            WebsiteTemplateSummary(
                key=key,
                name=value["name"],
                description=value["description"],
                preview_tagline=value["preview_tagline"],
            )
            for key, value in cls.TEMPLATE_LIBRARY.items()
        ]
        return WebsiteTemplatesResponse(items=items)

    @classmethod
    def _resolve_template(cls, template_key: str) -> dict[str, Any]:
        template = cls.TEMPLATE_LIBRARY.get(template_key)
        if not template:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Template is not supported",
            )
        return template

    @staticmethod
    def _format_template_value(value: Any, *, shop_name: str) -> Any:
        if isinstance(value, str):
            return value.format(shop_name=shop_name)

        if isinstance(value, list):
            return [
                WebsiteService._format_template_value(item, shop_name=shop_name)
                for item in value
            ]

        return value

    @classmethod
    def _resolve_template_sections(
        cls,
        *,
        template: dict[str, Any],
        shop_name: str,
    ) -> list[WebsiteSectionBlock]:
        raw_sections = template.get("sections", [])
        if not isinstance(raw_sections, list):
            return []

        sections: list[WebsiteSectionBlock] = []
        for raw_section in raw_sections:
            if not isinstance(raw_section, dict):
                continue

            formatted_section_payload = {
                key: cls._format_template_value(value, shop_name=shop_name)
                for key, value in raw_section.items()
            }
            sections.append(
                WebsiteSectionBlock.model_validate(formatted_section_payload)
            )

        return sections

    @staticmethod
    def _serialize_sections(sections: list[WebsiteSectionBlock]) -> str:
        return json.dumps(
            [section.model_dump(mode="json") for section in sections],
            separators=(",", ":"),
        )

    @staticmethod
    def _deserialize_sections(sections_json: str | None) -> list[WebsiteSectionBlock]:
        if not sections_json:
            return []

        try:
            parsed_payload = json.loads(sections_json)
        except json.JSONDecodeError:
            return []

        if not isinstance(parsed_payload, list):
            return []

        sections: list[WebsiteSectionBlock] = []
        for raw_section in parsed_payload:
            try:
                sections.append(WebsiteSectionBlock.model_validate(raw_section))
            except ValidationError:
                continue

        return sections

    @staticmethod
    def _build_live_url(subdomain: str) -> str:
        root_domain = settings.website_public_root_domain.strip().lower()
        if not root_domain:
            root_domain = "local"

        scheme = settings.website_public_scheme
        return f"{scheme}://{subdomain}.{root_domain}"

    def _ensure_config(self, *, shop_id: str, shop_name: str, shop_slug: str):
        existing = get_shop_website(self.db, shop_id=shop_id)
        if existing:
            return existing

        template_key = "clean-minimal"
        template = self._resolve_template(template_key)
        template_sections = self._resolve_template_sections(
            template=template,
            shop_name=shop_name,
        )

        created = create_shop_website(
            self.db,
            shop_id=shop_id,
            template_key=template_key,
            website_title=template["website_title"].format(shop_name=shop_name),
            hero_title=template["hero_title"].format(shop_name=shop_name),
            hero_subtitle=template["hero_subtitle"],
            about_text=template["about_text"].format(shop_name=shop_name),
            contact_phone="+92-300-0000000",
            contact_whatsapp="+92-300-0000000",
            sections_json=self._serialize_sections(template_sections),
            primary_color=template["primary_color"],
            accent_color=template["accent_color"],
            is_published=False,
        )
        self.db.commit()
        self.db.refresh(created)
        return created

    @staticmethod
    def _to_response(*, config, shop_slug: str) -> WebsiteConfigResponse:
        return WebsiteConfigResponse(
            shop_id=config.shop_id,
            subdomain=shop_slug,
            live_url=WebsiteService._build_live_url(shop_slug),
            template_key=config.template_key,
            website_title=config.website_title,
            hero_title=config.hero_title,
            hero_subtitle=config.hero_subtitle,
            about_text=config.about_text,
            contact_phone=config.contact_phone,
            contact_whatsapp=config.contact_whatsapp,
            sections=WebsiteService._deserialize_sections(config.sections_json),
            primary_color=config.primary_color,
            accent_color=config.accent_color,
            is_published=config.is_published,
        )

    def get_config(
        self,
        *,
        shop_id: str,
        shop_name: str,
        shop_slug: str,
    ) -> WebsiteConfigResponse:
        config = self._ensure_config(
            shop_id=shop_id,
            shop_name=shop_name,
            shop_slug=shop_slug,
        )
        return self._to_response(config=config, shop_slug=shop_slug)

    def update_config(
        self,
        *,
        shop_id: str,
        shop_name: str,
        shop_slug: str,
        actor_user_id: str | None,
        payload: WebsiteConfigUpdateRequest,
    ) -> WebsiteConfigResponse:
        config = self._ensure_config(
            shop_id=shop_id,
            shop_name=shop_name,
            shop_slug=shop_slug,
        )

        config.website_title = payload.website_title
        config.hero_title = payload.hero_title
        config.hero_subtitle = payload.hero_subtitle
        config.about_text = payload.about_text
        config.contact_phone = payload.contact_phone
        config.contact_whatsapp = payload.contact_whatsapp
        config.sections_json = self._serialize_sections(payload.sections)

        if payload.primary_color is not None:
            config.primary_color = payload.primary_color
        if payload.accent_color is not None:
            config.accent_color = payload.accent_color

        record_audit_event(
            self.db,
            event_type="website.config_update",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={
                "template_key": config.template_key,
                "section_count": len(payload.sections),
            },
        )
        self.db.commit()
        self.db.refresh(config)
        return self._to_response(config=config, shop_slug=shop_slug)

    def select_template(
        self,
        *,
        shop_id: str,
        shop_name: str,
        shop_slug: str,
        actor_user_id: str | None,
        template_key: str,
    ) -> WebsiteConfigResponse:
        config = self._ensure_config(
            shop_id=shop_id,
            shop_name=shop_name,
            shop_slug=shop_slug,
        )
        template = self._resolve_template(template_key)
        template_sections = self._resolve_template_sections(
            template=template,
            shop_name=shop_name,
        )

        config.template_key = template_key
        config.website_title = template["website_title"].format(shop_name=shop_name)
        config.hero_title = template["hero_title"].format(shop_name=shop_name)
        config.hero_subtitle = template["hero_subtitle"]
        config.about_text = template["about_text"].format(shop_name=shop_name)
        config.sections_json = self._serialize_sections(template_sections)
        config.primary_color = template["primary_color"]
        config.accent_color = template["accent_color"]

        record_audit_event(
            self.db,
            event_type="website.template_select",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"template_key": template_key},
        )
        self.db.commit()
        self.db.refresh(config)
        return self._to_response(config=config, shop_slug=shop_slug)

    def set_publish_status(
        self,
        *,
        shop_id: str,
        shop_name: str,
        shop_slug: str,
        actor_user_id: str | None,
        is_published: bool,
    ) -> WebsiteConfigResponse:
        config = self._ensure_config(
            shop_id=shop_id,
            shop_name=shop_name,
            shop_slug=shop_slug,
        )

        config.is_published = is_published
        config.published_at = datetime.now(UTC) if is_published else None

        record_audit_event(
            self.db,
            event_type="website.publish_toggle",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"is_published": is_published},
        )
        self.db.commit()
        self.db.refresh(config)
        return self._to_response(config=config, shop_slug=shop_slug)

    def get_published_website_by_slug(self, *, shop_slug: str) -> WebsiteConfigResponse:
        shop = get_shop_by_slug(self.db, slug=shop_slug)
        if not shop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website not found",
            )

        config = get_published_website_by_shop_id(self.db, shop_id=shop.id)
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Website is not published",
            )

        return self._to_response(config=config, shop_slug=shop.slug)
