from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Select, case, desc, func, select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.payroll_entry import PayrollEntry


def create_employee(
    db: Session,
    *,
    shop_id: str,
    code: str,
    name: str,
    role_title: str,
    phone: str | None,
) -> Employee:
    employee = Employee(
        shop_id=shop_id,
        code=code,
        name=name,
        role_title=role_title,
        phone=phone,
        is_active=True,
    )
    db.add(employee)
    db.flush()
    return employee


def get_employee_by_id(
    db: Session, *, shop_id: str, employee_id: str
) -> Employee | None:
    statement = select(Employee).where(
        Employee.id == employee_id, Employee.shop_id == shop_id
    )
    return db.scalar(statement)


def get_employee_by_code(
    db: Session, *, shop_id: str, code: str
) -> Employee | None:
    statement = select(Employee).where(
        Employee.shop_id == shop_id, Employee.code == code
    )
    return db.scalar(statement)


def list_employees(
    db: Session, *, shop_id: str, status: str | None, limit: int
) -> list[Employee]:
    statement: Select[tuple[Employee]] = select(Employee).where(
        Employee.shop_id == shop_id
    )
    if status == "active":
        statement = statement.where(Employee.is_active.is_(True))
    elif status == "inactive":
        statement = statement.where(Employee.is_active.is_(False))
    statement = statement.order_by(Employee.name, Employee.id).limit(limit)
    return list(db.scalars(statement).all())


def update_employee(
    db: Session,
    *,
    employee: Employee,
    name: str,
    role_title: str,
    phone: str | None,
    is_active: bool,
) -> Employee:
    employee.name = name
    employee.role_title = role_title
    employee.phone = phone
    employee.is_active = is_active
    db.flush()
    return employee


def create_payroll_entry(
    db: Session,
    *,
    shop_id: str,
    employee_id: str,
    period_start: date,
    period_end: date,
    payment_status: str,
    payment_method: str,
    gross_salary_paisa: int,
    bonus_paisa: int,
    deductions_paisa: int,
    net_salary_paisa: int,
    payout_date: date | None,
) -> PayrollEntry:
    entry = PayrollEntry(
        shop_id=shop_id,
        employee_id=employee_id,
        period_start=period_start,
        period_end=period_end,
        payment_status=payment_status,
        payment_method=payment_method,
        gross_salary_paisa=gross_salary_paisa,
        bonus_paisa=bonus_paisa,
        deductions_paisa=deductions_paisa,
        net_salary_paisa=net_salary_paisa,
        payout_date=payout_date,
    )
    db.add(entry)
    db.flush()
    return entry


def list_payroll_entries(
    db: Session,
    *,
    shop_id: str,
    limit: int,
    offset: int = 0,
    employee_id: str | None = None,
) -> list[PayrollEntry]:
    statement: Select[tuple[PayrollEntry]] = select(PayrollEntry).where(
        PayrollEntry.shop_id == shop_id
    )
    if employee_id is not None:
        statement = statement.where(PayrollEntry.employee_id == employee_id)
    statement = statement.order_by(
        desc(PayrollEntry.period_start), desc(PayrollEntry.created_at)
    ).limit(limit).offset(offset)
    return list(db.scalars(statement).unique().all())


def count_payroll_entries(
    db: Session, *, shop_id: str, employee_id: str | None = None
) -> int:
    clauses = [PayrollEntry.shop_id == shop_id]
    if employee_id is not None:
        clauses.append(PayrollEntry.employee_id == employee_id)
    return int(
        db.scalar(
            select(func.count()).select_from(PayrollEntry).where(*clauses)
        )
        or 0
    )


def get_payroll_summary(db: Session, *, shop_id: str) -> dict[str, int]:
    paid_case = case((PayrollEntry.payment_status == "paid", 1), else_=0)
    scheduled_case = case((PayrollEntry.payment_status == "scheduled", 1), else_=0)
    on_hold_case = case((PayrollEntry.payment_status == "on_hold", 1), else_=0)
    paid_amount_case = case(
        (PayrollEntry.payment_status == "paid", PayrollEntry.net_salary_paisa), else_=0
    )

    statement = select(
        func.count(PayrollEntry.id).label("total_entries"),
        func.count(func.distinct(PayrollEntry.employee_id)).label("total_staff"),
        func.coalesce(func.sum(paid_case), 0).label("paid_entries"),
        func.coalesce(func.sum(scheduled_case), 0).label("scheduled_entries"),
        func.coalesce(func.sum(on_hold_case), 0).label("on_hold_entries"),
        func.coalesce(func.sum(PayrollEntry.net_salary_paisa), 0).label(
            "total_committed_paisa"
        ),
        func.coalesce(func.sum(paid_amount_case), 0).label("total_paid_paisa"),
    ).where(PayrollEntry.shop_id == shop_id)

    row = db.execute(statement).one()
    return {
        "total_staff": int(row.total_staff or 0),
        "total_entries": int(row.total_entries or 0),
        "paid_entries": int(row.paid_entries or 0),
        "scheduled_entries": int(row.scheduled_entries or 0),
        "on_hold_entries": int(row.on_hold_entries or 0),
        "total_committed_paisa": int(row.total_committed_paisa or 0),
        "total_paid_paisa": int(row.total_paid_paisa or 0),
    }


def get_status_breakdown(db: Session, *, shop_id: str) -> list[dict[str, int | str]]:
    statement = (
        select(
            PayrollEntry.payment_status.label("payment_status"),
            func.count(PayrollEntry.id).label("entry_count"),
        )
        .where(PayrollEntry.shop_id == shop_id)
        .group_by(PayrollEntry.payment_status)
    )
    rows = db.execute(statement).all()

    counted = {str(row.payment_status): int(row.entry_count or 0) for row in rows}
    ordered_statuses = ["paid", "scheduled", "on_hold"]

    return [
        {"payment_status": status_value, "entry_count": counted.get(status_value, 0)}
        for status_value in ordered_statuses
    ]


def get_payment_method_breakdown(
    db: Session,
    *,
    shop_id: str,
) -> list[dict[str, int | str]]:
    statement = (
        select(
            PayrollEntry.payment_method.label("payment_method"),
            func.count(PayrollEntry.id).label("entry_count"),
        )
        .where(PayrollEntry.shop_id == shop_id)
        .group_by(PayrollEntry.payment_method)
    )

    rows = db.execute(statement).all()
    counted = {str(row.payment_method): int(row.entry_count or 0) for row in rows}

    return [
        {"payment_method": "bank_transfer", "entry_count": counted.get("bank_transfer", 0)},
        {"payment_method": "cash", "entry_count": counted.get("cash", 0)},
        {"payment_method": "wallet", "entry_count": counted.get("wallet", 0)},
    ]


def get_cycle_payouts(
    db: Session,
    *,
    shop_id: str,
    limit: int,
) -> list[dict[str, int | str]]:
    statement = (
        select(
            PayrollEntry.period_start.label("period_start"),
            func.coalesce(func.sum(PayrollEntry.net_salary_paisa), 0).label(
                "total_net_paisa"
            ),
            func.count(PayrollEntry.id).label("entry_count"),
        )
        .where(PayrollEntry.shop_id == shop_id)
        .group_by(PayrollEntry.period_start)
        .order_by(desc(PayrollEntry.period_start))
        .limit(limit)
    )

    rows = db.execute(statement).all()
    chart_points = [
        {
            "cycle_label": row.period_start.strftime("%Y-%m"),
            "total_net_paisa": int(row.total_net_paisa or 0),
            "entry_count": int(row.entry_count or 0),
        }
        for row in rows
    ]

    chart_points.reverse()
    return chart_points


def create_dummy_payroll_entries(db: Session, *, shop_id: str, count: int) -> int:
    now = datetime.now(UTC)
    token = now.strftime("%m%d%H%M%S")
    statuses = ["paid", "scheduled", "on_hold", "paid", "scheduled"]
    methods = ["bank_transfer", "cash", "wallet"]
    names = [
        "Ali Raza",
        "Ayesha Khan",
        "Fatima Noor",
        "Umer Siddiqui",
        "Hina Aslam",
    ]
    roles = ["Cashier", "Sales Associate", "Stock Manager", "Shift Lead"]

    for index in range(count):
        shifted_month_date = _shift_month(now.date(), -(index % 3))
        period_start = shifted_month_date.replace(day=1)
        period_end = _shift_month(period_start, 1) - timedelta(days=1)
        gross_salary_paisa = 150000 + ((index * 7000) % 120000)
        bonus_paisa = (index % 4) * 5000
        deductions_paisa = (index % 3) * 2000
        net_salary_paisa = gross_salary_paisa + bonus_paisa - deductions_paisa
        payment_status = statuses[index % len(statuses)]

        employee = create_employee(
            db,
            shop_id=shop_id,
            code=f"DUM-{token}-{index + 1:03d}",
            name=names[index % len(names)],
            role_title=roles[index % len(roles)],
            phone=None,
        )
        entry = PayrollEntry(
            shop_id=shop_id,
            employee_id=employee.id,
            period_start=period_start,
            period_end=period_end,
            payment_status=payment_status,
            payment_method=methods[index % len(methods)],
            gross_salary_paisa=gross_salary_paisa,
            bonus_paisa=bonus_paisa,
            deductions_paisa=deductions_paisa,
            net_salary_paisa=net_salary_paisa,
            payout_date=period_end if payment_status == "paid" else None,
        )
        db.add(entry)

    db.flush()
    return count


def _shift_month(base_date: date, month_delta: int) -> date:
    absolute_month = (base_date.year * 12 + (base_date.month - 1)) + month_delta
    year = absolute_month // 12
    month = absolute_month % 12 + 1
    day = min(base_date.day, 28)
    return date(year=year, month=month, day=day)
