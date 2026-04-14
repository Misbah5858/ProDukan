from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps.environment import require_non_production
from app.api.deps.auth import (
    AuthenticatedActor,
    require_actor_roles,
    require_authenticated_actor,
)
from app.core.database import get_db
from app.schemas.inventory import (
    InventoryDummyDataRequest,
    InventoryDummyDataResponse,
    InventoryItemCreateRequest,
    InventoryItemDeleteResponse,
    InventoryItemListResponse,
    InventoryItemResponse,
    InventoryItemUpdateRequest,
    InventoryOverviewResponse,
    StockAdjustmentRequest,
    StockAdjustmentResponse,
    StockMovementListResponse,
)
from app.services.inventory_service import InventoryService


router = APIRouter()


@router.get("/overview", response_model=InventoryOverviewResponse)
def get_inventory_overview(
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> InventoryOverviewResponse:
    """Return chart-ready inventory metrics for the authenticated shop."""
    return InventoryService(db).get_overview(shop_id=actor.shop_id)


@router.get("/items", response_model=InventoryItemListResponse)
def list_inventory_items(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=80),
    status_filter: Literal["all", "active", "inactive"] = Query(
        default="all", alias="status"
    ),
    sort: Literal[
        "created_at",
        "-created_at",
        "updated_at",
        "-updated_at",
        "name",
        "-name",
        "stock_quantity",
        "-stock_quantity",
        "unit_price_paisa",
        "-unit_price_paisa",
    ] = Query(default="-updated_at"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> InventoryItemListResponse:
    """List inventory items scoped to the authenticated tenant."""
    return InventoryService(db).list_items(
        shop_id=actor.shop_id,
        limit=limit,
        offset=offset,
        query=q,
        category=category,
        status=status_filter,
        sort=sort,
    )


@router.post(
    "/items",
    response_model=InventoryItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_inventory_item(
    payload: InventoryItemCreateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> InventoryItemResponse:
    """Create an inventory item for owner/manager roles within one tenant."""
    return InventoryService(db).create_item(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.put(
    "/items/{item_id}",
    response_model=InventoryItemResponse,
)
def update_inventory_item(
    item_id: str,
    payload: InventoryItemUpdateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> InventoryItemResponse:
    """Update one inventory item for owner/manager roles within one tenant."""
    return InventoryService(db).update_item(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        item_id=item_id,
        payload=payload,
    )


@router.post(
    "/items/{item_id}/adjust",
    response_model=StockAdjustmentResponse,
)
def adjust_inventory_stock(
    item_id: str,
    payload: StockAdjustmentRequest,
    background_tasks: BackgroundTasks,
    actor: AuthenticatedActor = Depends(
        require_actor_roles({"owner", "manager", "staff"})
    ),
    db: Session = Depends(get_db),
) -> StockAdjustmentResponse:
    """Apply one stock delta and record it in the stock ledger."""
    return InventoryService(db).adjust_stock(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        item_id=item_id,
        background_tasks=background_tasks,
        payload=payload,
    )


@router.get(
    "/items/{item_id}/movements",
    response_model=StockMovementListResponse,
)
def list_inventory_movements(
    item_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> StockMovementListResponse:
    """List stock ledger entries for one tenant item."""
    return InventoryService(db).list_movements(
        shop_id=actor.shop_id, item_id=item_id, limit=limit
    )


@router.delete(
    "/items/{item_id}",
    response_model=InventoryItemDeleteResponse,
)
def delete_inventory_item(
    item_id: str,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> InventoryItemDeleteResponse:
    """Delete one inventory item for owner/manager roles within one tenant."""
    return InventoryService(db).delete_item(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        item_id=item_id,
    )


@router.post(
    "/items/dummy-data",
    response_model=InventoryDummyDataResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_non_production)],
)
def create_inventory_dummy_data(
    payload: InventoryDummyDataRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> InventoryDummyDataResponse:
    """Generate bounded dummy inventory products in one tenant workspace."""
    return InventoryService(db).create_dummy_data(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        count=payload.count,
    )
