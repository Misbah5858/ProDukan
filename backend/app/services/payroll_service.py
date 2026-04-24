from uuid import uuid4

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event, record_failed_audit_event
from app.services.notification_service import (
    deliver_notification,
    enqueue_payroll_processed,
)
from app.repositories.payroll_repository import (
    count_payroll_entries,
    create_dummy_payroll_entries,
    create_employee,
    create_payroll_entry,
    get_cycle_payouts,
    get_employee_by_id,
    get_payment_method_breakdown,
    get_payroll_summary,
    get_status_breakdown,
    list_employees,
    list_payroll_entries,
    update_employee,
)
from app.schemas.payroll import (
    EmployeeCreateRequest,
    EmployeeDeleteResponse,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeUpdateRequest,
    PayrollDummyDataResponse,
    PayrollEntryCreateRequest,
    PayrollEntryListResponse,
    PayrollEntryResponse,
    PayrollOverviewResponse,
)


class PayrollService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_employee_response(employee) -> EmployeeResponse:
        return EmployeeResponse(
            id=employee.id,
            shop_id=employee.shop_id,
            code=employee.code,
            name=employee.name,
            role_title=employee.role_title,
            phone=employee.phone,
            is_active=employee.is_active,
        )

    @staticmethod
    def _to_entry_response(entry) -> PayrollEntryResponse:
        return PayrollEntryResponse(
            id=entry.id,
            shop_id=entry.shop_id,
            employee_id=entry.employee_id,
            employee_code=entry.employee.code,
            employee_name=entry.employee.name,
            role_title=entry.employee.role_title,
            period_start=entry.period_start,
            period_end=entry.period_end,
            cycle_label=entry.period_start.strftime("%Y-%m"),
            payment_status=entry.payment_status,
            payment_method=entry.payment_method,
            gross_salary_paisa=entry.gross_salary_paisa,
            bonus_paisa=entry.bonus_paisa,
            deductions_paisa=entry.deductions_paisa,
            net_salary_paisa=entry.net_salary_paisa,
            payout_date=entry.payout_date,
        )

    @staticmethod
    def _calculate_net_salary(
        *,
        gross_salary_paisa: int,
        bonus_paisa: int,
        deductions_paisa: int,
    ) -> int:
        net_salary_paisa = gross_salary_paisa + bonus_paisa - deductions_paisa
        if net_salary_paisa < 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Deductions cannot exceed gross plus bonus",
            )
        return net_salary_paisa

    def create_employee(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: EmployeeCreateRequest,
    ) -> EmployeeResponse:
        """Create a tenant employee; the code is generated when omitted."""
        code = payload.code or f"EMP-{uuid4().hex[:6].upper()}"
        try:
            employee = create_employee(
                self.db,
                shop_id=shop_id,
                code=code,
                name=payload.name,
                role_title=payload.role_title,
                phone=payload.phone,
            )
            record_audit_event(
                self.db,
                event_type="payroll.employee_create",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"employee_id": employee.id, "code": employee.code},
            )
            self.db.commit()
            self.db.refresh(employee)
        except IntegrityError as error:
            self.db.rollback()
            record_failed_audit_event(
                event_type="payroll.employee_create",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"code": code},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee code already exists for this shop",
            ) from error

        return self._to_employee_response(employee)

    def list_employees(
        self, *, shop_id: str, status_filter: str, limit: int
    ) -> EmployeeListResponse:
        """List employees for one tenant, optionally filtered by active status."""
        employees = list_employees(
            self.db, shop_id=shop_id, status=status_filter, limit=limit
        )
        return EmployeeListResponse(
            items=[self._to_employee_response(employee) for employee in employees]
        )

    def _get_employee_or_404(self, *, shop_id: str, employee_id: str):
        employee = get_employee_by_id(
            self.db, shop_id=shop_id, employee_id=employee_id
        )
        if employee is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee was not found",
            )
        return employee

    def update_employee_record(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        employee_id: str,
        payload: EmployeeUpdateRequest,
    ) -> EmployeeResponse:
        """Update employee metadata inside the tenant."""
        employee = self._get_employee_or_404(shop_id=shop_id, employee_id=employee_id)
        update_employee(
            self.db,
            employee=employee,
            name=payload.name,
            role_title=payload.role_title,
            phone=payload.phone,
            is_active=payload.is_active,
        )
        record_audit_event(
            self.db,
            event_type="payroll.employee_update",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={
                "employee_id": employee.id,
                "is_active": employee.is_active,
            },
        )
        self.db.commit()
        self.db.refresh(employee)
        return self._to_employee_response(employee)

    def deactivate_employee(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        employee_id: str,
    ) -> EmployeeDeleteResponse:
        """Soft-deactivate an employee so payroll history stays intact."""
        employee = self._get_employee_or_404(shop_id=shop_id, employee_id=employee_id)
        employee.is_active = False
        record_audit_event(
            self.db,
            event_type="payroll.employee_deactivate",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"employee_id": employee.id},
        )
        self.db.commit()
        return EmployeeDeleteResponse(deleted_employee_id=employee.id)

    def create_entry(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: PayrollEntryCreateRequest,
        background_tasks: BackgroundTasks | None = None,
    ) -> PayrollEntryResponse:
        """Create one payroll entry for an employee and period."""
        employee = self._get_employee_or_404(
            shop_id=shop_id, employee_id=payload.employee_id
        )
        if not employee.is_active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee is inactive",
            )

        try:
            net_salary_paisa = self._calculate_net_salary(
                gross_salary_paisa=payload.gross_salary_paisa,
                bonus_paisa=payload.bonus_paisa,
                deductions_paisa=payload.deductions_paisa,
            )
            entry = create_payroll_entry(
                self.db,
                shop_id=shop_id,
                employee_id=employee.id,
                period_start=payload.period_start,
                period_end=payload.period_end,
                payment_status=payload.payment_status,
                payment_method=payload.payment_method,
                gross_salary_paisa=payload.gross_salary_paisa,
                bonus_paisa=payload.bonus_paisa,
                deductions_paisa=payload.deductions_paisa,
                net_salary_paisa=net_salary_paisa,
                payout_date=payload.payout_date,
            )
            notification = None
            if entry.payment_status == "paid":
                notification = enqueue_payroll_processed(
                    self.db, shop_id=shop_id, entry=entry
                )
            record_audit_event(
                self.db,
                event_type="payroll.entry_create",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "entry_id": entry.id,
                    "employee_id": entry.employee_id,
                    "period_start": str(entry.period_start),
                    "payment_status": entry.payment_status,
                    "net_salary_paisa": entry.net_salary_paisa,
                },
            )
            self.db.commit()
            self.db.refresh(entry)
        except IntegrityError as error:
            self.db.rollback()
            record_failed_audit_event(
                event_type="payroll.entry_create",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={
                    "employee_id": payload.employee_id,
                    "period_start": str(payload.period_start),
                },
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee payroll record already exists for this period",
            ) from error

        if notification is not None and background_tasks is not None:
            background_tasks.add_task(deliver_notification, notification.id)
        return self._to_entry_response(entry)

    def list_entries(
        self, *, shop_id: str, limit: int, offset: int = 0
    ) -> PayrollEntryListResponse:
        """List recent payroll entries scoped to one tenant."""
        entries = list_payroll_entries(
            self.db, shop_id=shop_id, limit=limit, offset=offset
        )
        return PayrollEntryListResponse(
            items=[self._to_entry_response(entry) for entry in entries],
            total=count_payroll_entries(self.db, shop_id=shop_id),
            limit=limit,
            offset=offset,
        )

    def employee_history(
        self, *, shop_id: str, employee_id: str, limit: int, offset: int = 0
    ) -> PayrollEntryListResponse:
        """Return payroll entries for one employee, newest period first."""
        self._get_employee_or_404(shop_id=shop_id, employee_id=employee_id)
        entries = list_payroll_entries(
            self.db,
            shop_id=shop_id,
            limit=limit,
            offset=offset,
            employee_id=employee_id,
        )
        return PayrollEntryListResponse(
            items=[self._to_entry_response(entry) for entry in entries],
            total=count_payroll_entries(
                self.db, shop_id=shop_id, employee_id=employee_id
            ),
            limit=limit,
            offset=offset,
        )

    def create_dummy_data(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        count: int,
    ) -> PayrollDummyDataResponse:
        """Create bounded payroll dummy data for QA and demos."""
        created_entries = create_dummy_payroll_entries(
            self.db,
            shop_id=shop_id,
            count=count,
        )
        record_audit_event(
            self.db,
            event_type="payroll.dummy_data_create",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"count": count},
        )
        self.db.commit()
        return PayrollDummyDataResponse(created_entries=created_entries)

    def get_overview(self, *, shop_id: str) -> PayrollOverviewResponse:
        """Return payroll KPIs and chart-ready aggregates for one shop."""
        summary = get_payroll_summary(self.db, shop_id=shop_id)
        status_breakdown = get_status_breakdown(self.db, shop_id=shop_id)
        payment_method_breakdown = get_payment_method_breakdown(
            self.db,
            shop_id=shop_id,
        )
        cycle_payouts = get_cycle_payouts(self.db, shop_id=shop_id, limit=6)
        recent_entries = list_payroll_entries(self.db, shop_id=shop_id, limit=6)

        return PayrollOverviewResponse(
            summary=summary,
            status_breakdown=status_breakdown,
            payment_method_breakdown=payment_method_breakdown,
            cycle_payouts=cycle_payouts,
            recent_entries=[self._to_entry_response(entry) for entry in recent_entries],
        )
