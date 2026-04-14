from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event, record_failed_audit_event
from app.services.notification_service import deliver_notification, enqueue_low_stock
from app.repositories.inventory_repository import (
    apply_stock_delta,
    create_stock_entry,
    create_dummy_inventory_items,
    create_inventory_item,
    get_category_breakdown,
    get_inventory_item_by_id,
    get_inventory_summary,
    get_recent_activity,
    get_stock_level_buckets,
    count_inventory_items,
    list_inventory_items,
    list_stock_entries,
)
from app.schemas.inventory import (
    InventoryDummyDataResponse,
    StockAdjustmentRequest,
    StockAdjustmentResponse,
    StockEntryResponse,
    StockMovementListResponse,
    InventoryItemCreateRequest,
    InventoryItemDeleteResponse,
    InventoryItemListResponse,
    InventoryItemResponse,
    InventoryItemUpdateRequest,
    InventoryOverviewResponse,
)


class InventoryService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_entry_response(entry) -> StockEntryResponse:
        return StockEntryResponse(
            id=entry.id,
            item_id=entry.item_id,
            delta=entry.delta,
            reason=entry.reason,
            reference_type=entry.reference_type,
            reference_id=entry.reference_id,
            created_by=entry.created_by,
            created_at=entry.created_at,
        )

    @staticmethod
    def _to_item_response(item) -> InventoryItemResponse:
        return InventoryItemResponse(
            id=item.id,
            shop_id=item.shop_id,
            name=item.name,
            sku=item.sku,
            category=item.category,
            unit_price_paisa=item.unit_price_paisa,
            stock_quantity=item.stock_quantity,
            reorder_level=item.reorder_level,
            is_active=item.is_active,
        )

    def create_item(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: InventoryItemCreateRequest,
    ) -> InventoryItemResponse:
        """Create an inventory item scoped to the authenticated shop."""
        try:
            item = create_inventory_item(
                self.db,
                shop_id=shop_id,
                name=payload.name,
                sku=payload.sku,
                category=payload.category,
                unit_price_paisa=payload.unit_price_paisa,
                stock_quantity=payload.stock_quantity,
                reorder_level=payload.reorder_level,
                is_active=payload.is_active,
            )
            record_audit_event(
                self.db,
                event_type="inventory.item_create",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "item_id": item.id,
                    "sku": item.sku,
                    "stock_quantity": item.stock_quantity,
                },
            )
            self.db.commit()
            self.db.refresh(item)
        except IntegrityError as error:
            self.db.rollback()
            record_failed_audit_event(
                event_type="inventory.item_create",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"sku": payload.sku},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="SKU already exists for this shop",
            ) from error

        return self._to_item_response(item)

    def create_dummy_data(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        count: int,
    ) -> InventoryDummyDataResponse:
        """Create bounded dummy inventory rows for one tenant workspace."""
        created_items = create_dummy_inventory_items(
            self.db,
            shop_id=shop_id,
            count=count,
        )
        record_audit_event(
            self.db,
            event_type="inventory.dummy_data_create",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"count": count},
        )
        self.db.commit()
        return InventoryDummyDataResponse(created_items=created_items)

    def list_items(
        self,
        *,
        shop_id: str,
        limit: int,
        offset: int = 0,
        query: str | None = None,
        category: str | None = None,
        status: str | None = None,
        sort: str = "-updated_at",
    ) -> InventoryItemListResponse:
        """List filtered inventory items for a shop with a total count."""
        items = list_inventory_items(
            self.db,
            shop_id=shop_id,
            limit=limit,
            offset=offset,
            query=query,
            category=category,
            status=status,
            sort=sort,
        )
        total = count_inventory_items(
            self.db,
            shop_id=shop_id,
            query=query,
            category=category,
            status=status,
        )
        return InventoryItemListResponse(
            items=[self._to_item_response(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    def update_item(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        item_id: str,
        payload: InventoryItemUpdateRequest,
    ) -> InventoryItemResponse:
        """Update an inventory item scoped to the authenticated shop."""
        item = get_inventory_item_by_id(self.db, shop_id=shop_id, item_id=item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item was not found",
            )

        if (
            payload.stock_quantity is not None
            and payload.stock_quantity != item.stock_quantity
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Use the stock adjustment endpoint to change stock",
            )

        previous_stock_quantity = item.stock_quantity
        previous_reorder_level = item.reorder_level
        previous_is_active = item.is_active

        item.name = payload.name
        item.sku = payload.sku
        item.category = payload.category
        item.unit_price_paisa = payload.unit_price_paisa
        item.reorder_level = payload.reorder_level
        item.is_active = payload.is_active

        try:
            record_audit_event(
                self.db,
                event_type="inventory.item_update",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "item_id": item.id,
                    "sku": item.sku,
                    "previous_stock_quantity": previous_stock_quantity,
                    "new_stock_quantity": item.stock_quantity,
                    "previous_reorder_level": previous_reorder_level,
                    "new_reorder_level": item.reorder_level,
                    "previous_is_active": previous_is_active,
                    "new_is_active": item.is_active,
                },
            )
            self.db.commit()
            self.db.refresh(item)
        except IntegrityError as error:
            self.db.rollback()
            record_failed_audit_event(
                event_type="inventory.item_update",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"item_id": item_id, "sku": payload.sku},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="SKU already exists for this shop",
            ) from error

        return self._to_item_response(item)

    def delete_item(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        item_id: str,
    ) -> InventoryItemDeleteResponse:
        """Delete an inventory item scoped to the authenticated shop."""
        item = get_inventory_item_by_id(self.db, shop_id=shop_id, item_id=item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item was not found",
            )

        deleted_item_id = item.id
        deleted_item_sku = item.sku
        deleted_stock_quantity = item.stock_quantity

        item.is_active = False
        record_audit_event(
            self.db,
            event_type="inventory.item_deactivate",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={
                "item_id": deleted_item_id,
                "sku": deleted_item_sku,
                "stock_quantity": deleted_stock_quantity,
            },
        )
        self.db.commit()

        return InventoryItemDeleteResponse(deleted_item_id=deleted_item_id)

    def adjust_stock(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        item_id: str,
        payload: StockAdjustmentRequest,
        background_tasks: BackgroundTasks | None = None,
    ) -> StockAdjustmentResponse:
        """Apply one stock delta atomically and record it in the ledger."""
        item = get_inventory_item_by_id(self.db, shop_id=shop_id, item_id=item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item was not found",
            )

        new_stock_quantity = apply_stock_delta(
            self.db, shop_id=shop_id, item_id=item_id, delta=payload.delta
        )
        if new_stock_quantity is None:
            self.db.rollback()
            if get_inventory_item_by_id(self.db, shop_id=shop_id, item_id=item_id) is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Inventory item was not found",
                )
            record_failed_audit_event(
                event_type="inventory.stock_adjust",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"item_id": item_id, "delta": payload.delta},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Insufficient stock for this adjustment",
            )

        entry = create_stock_entry(
            self.db,
            shop_id=shop_id,
            item_id=item_id,
            delta=payload.delta,
            reason=payload.reason,
            reference_type=payload.reference_type,
            reference_id=payload.reference_id,
            created_by=actor_user_id,
        )
        notification = None
        if new_stock_quantity <= item.reorder_level:
            notification = enqueue_low_stock(
                self.db,
                shop_id=shop_id,
                item=item,
                stock_quantity=new_stock_quantity,
            )
        record_audit_event(
            self.db,
            event_type="inventory.stock_adjust",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={
                "item_id": item_id,
                "delta": payload.delta,
                "new_stock_quantity": new_stock_quantity,
                "reason": payload.reason,
                "entry_id": entry.id,
            },
        )
        self.db.commit()
        self.db.refresh(item)
        self.db.refresh(entry)
        if notification is not None and background_tasks is not None:
            background_tasks.add_task(deliver_notification, notification.id)

        return StockAdjustmentResponse(
            item=self._to_item_response(item),
            entry=self._to_entry_response(entry),
        )

    def list_movements(
        self, *, shop_id: str, item_id: str, limit: int
    ) -> StockMovementListResponse:
        """List stock ledger entries for one tenant item, newest first."""
        item = get_inventory_item_by_id(self.db, shop_id=shop_id, item_id=item_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Inventory item was not found",
            )

        entries = list_stock_entries(
            self.db, shop_id=shop_id, item_id=item_id, limit=limit
        )
        return StockMovementListResponse(
            entries=[self._to_entry_response(entry) for entry in entries]
        )

    def get_overview(self, *, shop_id: str) -> InventoryOverviewResponse:
        """Return inventory KPIs and chart-ready aggregates for a shop."""
        summary = get_inventory_summary(self.db, shop_id=shop_id)
        category_breakdown = get_category_breakdown(self.db, shop_id=shop_id, limit=6)
        stock_level_buckets = get_stock_level_buckets(self.db, shop_id=shop_id)
        recent_activity = get_recent_activity(self.db, shop_id=shop_id, days=7)
        recent_items = list_inventory_items(self.db, shop_id=shop_id, limit=5)

        return InventoryOverviewResponse(
            summary=summary,
            category_breakdown=category_breakdown,
            stock_level_buckets=stock_level_buckets,
            recent_activity=recent_activity,
            recent_items=[self._to_item_response(item) for item in recent_items],
        )
