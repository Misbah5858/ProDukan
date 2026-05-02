from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps.auth import (
    AuthenticatedActor,
    require_actor_roles,
    require_authenticated_actor,
)
from app.core.database import get_db
from app.repositories.auth_repository import get_shop_by_id
from app.schemas.website import (
    WebsiteConfigResponse,
    WebsiteConfigUpdateRequest,
    WebsitePublishRequest,
    WebsiteTemplateSelectRequest,
    WebsiteTemplatesResponse,
)
from app.services.website_service import WebsiteService


router = APIRouter()


def _get_shop_name_by_id(*, db: Session, shop_id: str) -> str:
    shop = get_shop_by_id(db, shop_id)
    if not shop:
        return "Your Shop"
    return shop.name


@router.get("/templates", response_model=WebsiteTemplatesResponse)
def list_website_templates(
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
) -> WebsiteTemplatesResponse:
    """List available website starter templates for authenticated tenants."""
    _ = actor
    return WebsiteService.list_templates()


@router.get("/config", response_model=WebsiteConfigResponse)
def get_website_config(
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> WebsiteConfigResponse:
    """Return tenant website config and live subdomain URL."""
    shop_name = _get_shop_name_by_id(db=db, shop_id=actor.shop_id)
    return WebsiteService(db).get_config(
        shop_id=actor.shop_id,
        shop_name=shop_name,
        shop_slug=actor.shop_slug,
    )


@router.put("/config", response_model=WebsiteConfigResponse)
def update_website_config(
    payload: WebsiteConfigUpdateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> WebsiteConfigResponse:
    """Update tenant website content and colors for owner/manager roles."""
    shop_name = _get_shop_name_by_id(db=db, shop_id=actor.shop_id)
    return WebsiteService(db).update_config(
        shop_id=actor.shop_id,
        shop_name=shop_name,
        shop_slug=actor.shop_slug,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.put("/template", response_model=WebsiteConfigResponse)
def select_website_template(
    payload: WebsiteTemplateSelectRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> WebsiteConfigResponse:
    """Apply one starter template to tenant website config."""
    shop_name = _get_shop_name_by_id(db=db, shop_id=actor.shop_id)
    return WebsiteService(db).select_template(
        shop_id=actor.shop_id,
        shop_name=shop_name,
        shop_slug=actor.shop_slug,
        actor_user_id=actor.user_id,
        template_key=payload.template_key,
    )


@router.put("/publish", response_model=WebsiteConfigResponse)
def publish_website(
    payload: WebsitePublishRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> WebsiteConfigResponse:
    """Toggle tenant website live publish status."""
    shop_name = _get_shop_name_by_id(db=db, shop_id=actor.shop_id)
    return WebsiteService(db).set_publish_status(
        shop_id=actor.shop_id,
        shop_name=shop_name,
        shop_slug=actor.shop_slug,
        actor_user_id=actor.user_id,
        is_published=payload.is_published,
    )


@router.get("/public/{shop_slug}", response_model=WebsiteConfigResponse)
def get_public_website(
    shop_slug: str,
    db: Session = Depends(get_db),
) -> WebsiteConfigResponse:
    """Return published website content for a shop subdomain slug."""
    return WebsiteService(db).get_published_website_by_slug(shop_slug=shop_slug)
