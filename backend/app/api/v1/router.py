from fastapi import APIRouter

from app.api.v1.endpoints.audit import router as audit_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.inventory import router as inventory_router
from app.api.v1.endpoints.notifications import router as notifications_router
from app.api.v1.endpoints.payroll import router as payroll_router
from app.api.v1.endpoints.reports import router as reports_router
from app.api.v1.endpoints.sales import router as sales_router
from app.api.v1.endpoints.shops import router as shops_router
from app.api.v1.endpoints.website import router as website_router


api_router = APIRouter()
api_router.include_router(health_router, prefix="/health", tags=["health"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(audit_router, prefix="/audit", tags=["audit"])
api_router.include_router(
    notifications_router, prefix="/notifications", tags=["notifications"]
)
api_router.include_router(inventory_router, prefix="/inventory", tags=["inventory"])
api_router.include_router(sales_router, prefix="/sales", tags=["sales"])
api_router.include_router(payroll_router, prefix="/payroll", tags=["payroll"])
api_router.include_router(reports_router, prefix="/reports", tags=["reports"])
api_router.include_router(website_router, prefix="/website", tags=["website"])
api_router.include_router(shops_router, prefix="/shops", tags=["shops"])
