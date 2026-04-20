from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps.environment import require_non_production
from app.api.deps.auth import (
    AuthenticatedActor,
    require_actor_roles,
    require_authenticated_actor,
)
from app.core.database import get_db
from app.schemas.sales import (
    SalesDummyDataRequest,
    SalesDummyDataResponse,
    SalesOrderCreateRequest,
    SalesOrderListResponse,
    SalesOrderResponse,
    SalesOrderStatusUpdateRequest,
    SalesOverviewResponse,
)
from app.services.sales_service import SalesService


router = APIRouter()


@router.get("/overview", response_model=SalesOverviewResponse)
def get_sales_overview(
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> SalesOverviewResponse:
    """Return chart-ready sales metrics scoped to the authenticated shop."""
    return SalesService(db).get_overview(shop_id=actor.shop_id)


@router.get("/orders", response_model=SalesOrderListResponse)
def list_sales_orders(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> SalesOrderListResponse:
    """List recent sales orders for the current tenant."""
    return SalesService(db).list_orders(
        shop_id=actor.shop_id, limit=limit, offset=offset
    )


@router.post(
    "/orders",
    response_model=SalesOrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sales_order(
    payload: SalesOrderCreateRequest,
    actor: AuthenticatedActor = Depends(
        require_actor_roles({"owner", "manager", "staff"})
    ),
    db: Session = Depends(get_db),
) -> SalesOrderResponse:
    """Create a sales order for owner or manager roles only."""
    return SalesService(db).create_order(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.patch(
    "/orders/{order_id}/status",
    response_model=SalesOrderResponse,
)
def update_sales_order_status(
    order_id: str,
    payload: SalesOrderStatusUpdateRequest,
    background_tasks: BackgroundTasks,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> SalesOrderResponse:
    """Move an order status through the allowed transitions."""
    return SalesService(db).update_order_status(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        order_id=order_id,
        payload=payload,
        background_tasks=background_tasks,
    )


@router.post(
    "/orders/dummy-data",
    response_model=SalesDummyDataResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_non_production)],
)
def create_sales_dummy_data(
    payload: SalesDummyDataRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> SalesDummyDataResponse:
    """Generate bounded dummy orders for module testing inside one tenant."""
    return SalesService(db).create_dummy_data(
        shop_id=actor.shop_id, count=payload.count
    )
