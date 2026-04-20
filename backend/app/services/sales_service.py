from uuid import uuid4

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event, record_failed_audit_event
from app.services.notification_service import (
    deliver_notification,
    enqueue_order_cancelled,
)
from app.repositories.inventory_repository import (
    apply_stock_delta,
    create_stock_entry,
    list_active_items_by_ids,
)
from app.repositories.sales_repository import (
    count_sales_orders,
    create_dummy_sales_orders,
    create_sales_order,
    create_sales_order_item,
    get_daily_revenue,
    get_payment_method_breakdown,
    get_sales_order_by_id,
    get_sales_summary,
    get_status_breakdown,
    list_sales_orders,
    transition_sales_order_status,
)
from app.schemas.sales import (
    SalesDummyDataResponse,
    SalesOrderCreateRequest,
    SalesOrderListResponse,
    SalesOrderResponse,
    SalesOrderStatusUpdateRequest,
    SalesOverviewResponse,
)


class SalesService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_order_response(order) -> SalesOrderResponse:
        return SalesOrderResponse(
            id=order.id,
            shop_id=order.shop_id,
            order_code=order.order_code,
            customer_name=order.customer_name,
            status=order.status,
            payment_method=order.payment_method,
            total_amount_paisa=order.total_amount_paisa,
            items=[
                {
                    "product_id": item.product_id,
                    "product_name": item.product_name,
                    "product_sku": item.product_sku,
                    "quantity": item.quantity,
                    "unit_price_paisa": item.unit_price_paisa,
                    "line_total_paisa": item.line_total_paisa,
                }
                for item in order.items
            ],
        )

    def create_order(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: SalesOrderCreateRequest,
    ) -> SalesOrderResponse:
        """Create an order, deduct stock, and write the ledger atomically."""
        product_ids = [item.product_id for item in payload.items]
        products = list_active_items_by_ids(
            self.db, shop_id=shop_id, item_ids=product_ids
        )
        products_by_id = {product.id: product for product in products}
        if len(products_by_id) != len(product_ids):
            record_failed_audit_event(
                event_type="sales.order_create",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"reason": "product_unavailable", "product_ids": product_ids},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="One or more products are unavailable",
            )

        lines = [
            (
                item,
                products_by_id[item.product_id],
                products_by_id[item.product_id].unit_price_paisa * item.quantity,
            )
            for item in payload.items
        ]
        total_amount_paisa = sum(line_total for _, _, line_total in lines)
        order_code = payload.order_code or f"ORD-{uuid4().hex[:8].upper()}"

        try:
            order = create_sales_order(
                self.db,
                shop_id=shop_id,
                order_code=order_code,
                customer_name=payload.customer_name,
                status=payload.status,
                payment_method=payload.payment_method,
                total_amount_paisa=total_amount_paisa,
            )

            for item, product, line_total in lines:
                if (
                    apply_stock_delta(
                        self.db,
                        shop_id=shop_id,
                        item_id=product.id,
                        delta=-item.quantity,
                    )
                    is None
                ):
                    self.db.rollback()
                    record_failed_audit_event(
                        event_type="sales.order_create",
                        outcome="conflict",
                        shop_id=shop_id,
                        actor_user_id=actor_user_id,
                        metadata={
                            "reason": "insufficient_stock",
                            "product_id": product.id,
                        },
                    )
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Insufficient stock for {product.name}",
                    )

                create_sales_order_item(
                    self.db,
                    shop_id=shop_id,
                    order_id=order.id,
                    product_id=product.id,
                    product_name=product.name,
                    product_sku=product.sku,
                    quantity=item.quantity,
                    unit_price_paisa=product.unit_price_paisa,
                    line_total_paisa=line_total,
                )
                create_stock_entry(
                    self.db,
                    shop_id=shop_id,
                    item_id=product.id,
                    delta=-item.quantity,
                    reason="sale",
                    reference_type="order",
                    reference_id=order.id,
                    created_by=actor_user_id,
                )

            record_audit_event(
                self.db,
                event_type="sales.order_create",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "order_id": order.id,
                    "order_code": order.order_code,
                    "total_amount_paisa": order.total_amount_paisa,
                    "line_count": len(lines),
                },
            )
            self.db.commit()
            self.db.refresh(order)
        except IntegrityError as error:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Order code already exists for this shop",
            ) from error

        return self._to_order_response(order)

    ORDER_STATUS_TRANSITIONS = {
        "pending": {"paid", "cancelled"},
        "paid": {"cancelled"},
        "cancelled": set(),
    }

    def update_order_status(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        order_id: str,
        payload: SalesOrderStatusUpdateRequest,
        background_tasks: BackgroundTasks | None = None,
    ) -> SalesOrderResponse:
        """Move an order through the allowed transitions, restoring stock once."""
        order = get_sales_order_by_id(self.db, shop_id=shop_id, order_id=order_id)
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Sales order was not found",
            )

        previous_status = order.status
        target_status = payload.status

        if target_status == previous_status:
            self.db.rollback()
            return self._to_order_response(order)

        if target_status not in self.ORDER_STATUS_TRANSITIONS.get(
            previous_status, set()
        ):
            record_failed_audit_event(
                event_type="sales.order_status",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "order_id": order_id,
                    "from": previous_status,
                    "to": target_status,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot move an order from {previous_status} to {target_status}",
            )

        if not transition_sales_order_status(
            self.db,
            shop_id=shop_id,
            order_id=order_id,
            from_status=previous_status,
            to_status=target_status,
        ):
            self.db.rollback()
            current = get_sales_order_by_id(
                self.db, shop_id=shop_id, order_id=order_id
            )
            if current is not None and current.status == target_status:
                return self._to_order_response(current)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Order status changed while processing the request",
            )

        restored_items = 0
        if target_status == "cancelled":
            for item in order.items:
                apply_stock_delta(
                    self.db,
                    shop_id=shop_id,
                    item_id=item.product_id,
                    delta=item.quantity,
                )
                create_stock_entry(
                    self.db,
                    shop_id=shop_id,
                    item_id=item.product_id,
                    delta=item.quantity,
                    reason="order_cancel",
                    reference_type="order",
                    reference_id=order_id,
                    created_by=actor_user_id,
                )
                restored_items += 1

        notification = None
        if target_status == "cancelled":
            notification = enqueue_order_cancelled(
                self.db, shop_id=shop_id, order=order
            )
        record_audit_event(
            self.db,
            event_type="sales.order_status",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={
                "order_id": order_id,
                "from": previous_status,
                "to": target_status,
                "restored_items": restored_items,
            },
        )
        self.db.commit()
        self.db.refresh(order)
        if notification is not None and background_tasks is not None:
            background_tasks.add_task(deliver_notification, notification.id)

        return self._to_order_response(order)

    def list_orders(
        self, *, shop_id: str, limit: int, offset: int = 0
    ) -> SalesOrderListResponse:
        """Return recent sales orders for one tenant."""
        orders = list_sales_orders(
            self.db, shop_id=shop_id, limit=limit, offset=offset
        )
        return SalesOrderListResponse(
            items=[self._to_order_response(order) for order in orders],
            total=count_sales_orders(self.db, shop_id=shop_id),
            limit=limit,
            offset=offset,
        )

    def create_dummy_data(self, *, shop_id: str, count: int) -> SalesDummyDataResponse:
        """Create deterministic dummy orders for testing and demos."""
        created_orders = create_dummy_sales_orders(
            self.db, shop_id=shop_id, count=count
        )
        self.db.commit()
        return SalesDummyDataResponse(created_orders=created_orders)

    def get_overview(self, *, shop_id: str) -> SalesOverviewResponse:
        """Return chart-ready sales KPIs and breakdowns for one shop."""
        summary = get_sales_summary(self.db, shop_id=shop_id)
        status_breakdown = get_status_breakdown(self.db, shop_id=shop_id)
        payment_method_breakdown = get_payment_method_breakdown(
            self.db, shop_id=shop_id
        )
        daily_revenue = get_daily_revenue(self.db, shop_id=shop_id, days=7)
        recent_orders = list_sales_orders(self.db, shop_id=shop_id, limit=6)

        return SalesOverviewResponse(
            summary=summary,
            status_breakdown=status_breakdown,
            payment_method_breakdown=payment_method_breakdown,
            daily_revenue=daily_revenue,
            recent_orders=[self._to_order_response(order) for order in recent_orders],
        )
