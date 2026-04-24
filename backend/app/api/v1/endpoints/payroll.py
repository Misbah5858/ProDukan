from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps.auth import AuthenticatedActor, require_actor_roles
from app.api.deps.environment import require_non_production
from app.core.database import get_db
from app.schemas.payroll import (
    EmployeeCreateRequest,
    EmployeeDeleteResponse,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeUpdateRequest,
    PayrollDummyDataRequest,
    PayrollDummyDataResponse,
    PayrollEntryCreateRequest,
    PayrollEntryListResponse,
    PayrollEntryResponse,
    PayrollOverviewResponse,
)
from app.services.payroll_service import PayrollService


router = APIRouter()


@router.get("/overview", response_model=PayrollOverviewResponse)
def get_payroll_overview(
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> PayrollOverviewResponse:
    """Return payroll charts and summary metrics for one authenticated tenant."""
    return PayrollService(db).get_overview(shop_id=actor.shop_id)


@router.get("/employees", response_model=EmployeeListResponse)
def list_employees(
    status_filter: str = Query(default="all", alias="status", pattern="^(all|active|inactive)$"),
    limit: int = Query(default=100, ge=1, le=100),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> EmployeeListResponse:
    """List employees for the authenticated tenant."""
    return PayrollService(db).list_employees(
        shop_id=actor.shop_id, status_filter=status_filter, limit=limit
    )


@router.post(
    "/employees",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_employee(
    payload: EmployeeCreateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    """Create an employee for owner/manager roles."""
    return PayrollService(db).create_employee(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.put("/employees/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: str,
    payload: EmployeeUpdateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> EmployeeResponse:
    """Update employee metadata for owner/manager roles."""
    return PayrollService(db).update_employee_record(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        employee_id=employee_id,
        payload=payload,
    )


@router.delete("/employees/{employee_id}", response_model=EmployeeDeleteResponse)
def delete_employee(
    employee_id: str,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> EmployeeDeleteResponse:
    """Soft-deactivate an employee while keeping payroll history."""
    return PayrollService(db).deactivate_employee(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        employee_id=employee_id,
    )


@router.get(
    "/employees/{employee_id}/history",
    response_model=PayrollEntryListResponse,
)
def get_employee_history(
    employee_id: str,
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> PayrollEntryListResponse:
    """Return payroll history for one employee."""
    return PayrollService(db).employee_history(
        shop_id=actor.shop_id,
        employee_id=employee_id,
        limit=limit,
        offset=offset,
    )


@router.get("/entries", response_model=PayrollEntryListResponse)
def list_payroll_entries(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10_000),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> PayrollEntryListResponse:
    """List recent payroll entries for the current tenant."""
    return PayrollService(db).list_entries(
        shop_id=actor.shop_id, limit=limit, offset=offset
    )


@router.post(
    "/entries",
    response_model=PayrollEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_payroll_entry(
    payload: PayrollEntryCreateRequest,
    background_tasks: BackgroundTasks,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> PayrollEntryResponse:
    """Create payroll entries for owner or manager roles only."""
    return PayrollService(db).create_entry(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
        background_tasks=background_tasks,
    )


@router.post(
    "/entries/dummy-data",
    response_model=PayrollDummyDataResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_non_production)],
)
def create_payroll_dummy_data(
    payload: PayrollDummyDataRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> PayrollDummyDataResponse:
    """Generate bounded dummy payroll rows for testing in one tenant."""
    return PayrollService(db).create_dummy_data(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        count=payload.count,
    )
