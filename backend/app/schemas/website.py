import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


BLOCKED_TOKENS = ("<script", "</script", "<style", "</style")
SECTION_ID_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,47})$")


def _normalize_text(value: str | None) -> str | None:
    if value is None:
        return None

    normalized_value = " ".join(value.strip().split())
    if not normalized_value:
        raise ValueError("must not be blank")

    lower_value = normalized_value.lower()
    if any(token in lower_value for token in BLOCKED_TOKENS):
        raise ValueError("contains unsupported markup")

    return normalized_value


class WebsiteSectionBlock(BaseModel):
    id: str = Field(min_length=2, max_length=48)
    type: Literal["products", "cta", "text", "image"]
    title: str = Field(min_length=2, max_length=120)
    subtitle: str | None = Field(default=None, max_length=220)
    content: str | None = Field(default=None, max_length=1200)
    cta_label: str | None = Field(default=None, max_length=80)
    cta_href: str | None = Field(default=None, max_length=260)
    image_url: str | None = Field(default=None, max_length=400)
    image_alt: str | None = Field(default=None, max_length=160)
    product_names: list[str] = Field(default_factory=list, max_length=12)

    @field_validator("id")
    @classmethod
    def normalize_id(cls, value: str) -> str:
        normalized_value = "-".join(value.strip().lower().split())
        if not SECTION_ID_PATTERN.fullmatch(normalized_value):
            raise ValueError("must use lowercase letters, numbers, and hyphens")
        return normalized_value

    @field_validator(
        "title",
        "subtitle",
        "content",
        "cta_label",
        "cta_href",
        "image_url",
        "image_alt",
    )
    @classmethod
    def normalize_section_text(cls, value: str | None) -> str | None:
        return _normalize_text(value)

    @field_validator("cta_href")
    @classmethod
    def validate_cta_href(cls, value: str | None) -> str | None:
        if value is None:
            return None

        allowed_prefixes = ("/", "http://", "https://", "tel:", "mailto:")
        if not value.startswith(allowed_prefixes):
            raise ValueError("must start with /, http://, https://, tel:, or mailto:")

        return value

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        if value is None:
            return None

        allowed_prefixes = ("/", "http://", "https://")
        if not value.startswith(allowed_prefixes):
            raise ValueError("image_url must start with /, http://, or https://")

        return value

    @field_validator("product_names")
    @classmethod
    def normalize_product_names(cls, value: list[str]) -> list[str]:
        normalized_items: list[str] = []
        for raw_item in value:
            normalized_item = _normalize_text(raw_item)
            if normalized_item is None:
                continue
            if len(normalized_item) > 80:
                raise ValueError("product names must be 80 characters or less")
            normalized_items.append(normalized_item)
        return normalized_items

    @model_validator(mode="after")
    def validate_type_specific_requirements(self):
        if self.type == "products" and not self.product_names:
            raise ValueError("products section must contain at least one product name")

        if self.type == "cta":
            if bool(self.cta_label) != bool(self.cta_href):
                raise ValueError("cta_label and cta_href must be provided together")
            if not self.content:
                raise ValueError("cta section must include content")

        if self.type == "text" and not self.content:
            raise ValueError("text section must include content")

        if self.type == "image" and not self.image_url:
            raise ValueError("image section must include image_url")

        return self


class WebsiteTemplateSummary(BaseModel):
    key: str
    name: str
    description: str
    preview_tagline: str


class WebsiteTemplatesResponse(BaseModel):
    items: list[WebsiteTemplateSummary]


class WebsiteConfigResponse(BaseModel):
    shop_id: str
    subdomain: str
    live_url: str
    template_key: str
    website_title: str
    hero_title: str
    hero_subtitle: str
    about_text: str
    contact_phone: str
    contact_whatsapp: str | None
    sections: list[WebsiteSectionBlock]
    primary_color: str
    accent_color: str
    is_published: bool


class WebsiteConfigUpdateRequest(BaseModel):
    website_title: str = Field(min_length=3, max_length=140)
    hero_title: str = Field(min_length=3, max_length=180)
    hero_subtitle: str = Field(min_length=5, max_length=400)
    about_text: str = Field(min_length=20, max_length=1200)
    contact_phone: str = Field(min_length=5, max_length=30)
    contact_whatsapp: str | None = Field(default=None, max_length=30)
    sections: list[WebsiteSectionBlock] = Field(default_factory=list, max_length=20)
    primary_color: str | None = Field(default=None, min_length=7, max_length=7)
    accent_color: str | None = Field(default=None, min_length=7, max_length=7)

    @field_validator(
        "website_title",
        "hero_title",
        "hero_subtitle",
        "about_text",
        "contact_phone",
        "contact_whatsapp",
    )
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return _normalize_text(value)

    @field_validator("primary_color", "accent_color")
    @classmethod
    def validate_hex_color(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized_value = value.strip().lower()
        if len(normalized_value) != 7 or not normalized_value.startswith("#"):
            raise ValueError("must be in #rrggbb format")

        hex_part = normalized_value[1:]
        allowed = set("0123456789abcdef")
        if any(char not in allowed for char in hex_part):
            raise ValueError("must be in #rrggbb format")

        return normalized_value


class WebsiteTemplateSelectRequest(BaseModel):
    template_key: str = Field(min_length=2, max_length=40)

    @field_validator("template_key")
    @classmethod
    def normalize_template_key(cls, value: str) -> str:
        return "-".join(value.strip().lower().split())


class WebsitePublishRequest(BaseModel):
    is_published: bool
