from datetime import UTC, date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps.auth import AuthenticatedActor, require_actor_roles
from app.core.database import get_db
from app.repositories.reports_repository import REPORT_MODULES
from app.schemas.reports import ReportsOverviewResponse
from app.services.export_service import (
    CSV_ROW_LIMIT,
    PDF_ROW_LIMIT,
    ExportFormat,
    ExportType,
    export_report,
)
from app.services.reports_service import ReportsService


router = APIRouter()


def _resolve_range(
    *, start: date | None, end: date | None, period_days: int
) -> tuple[date, date]:
    if (start is None) != (end is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start and end must be provided together",
        )

    end_date = end or datetime.now(UTC).date()
    start_date = start or end_date - timedelta(days=period_days - 1)
    if start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="start must be on or before end",
        )
    if (end_date - start_date).days + 1 > 366:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Date range must be at most 366 days",
        )
    return start_date, end_date


@router.get("/overview", response_model=ReportsOverviewResponse)
def get_reports_overview(
    period_days: int = Query(default=14, ge=7, le=90),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    module: list[str] | None = Query(default=None),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> ReportsOverviewResponse:
    """Return aggregate reports for one tenant, optionally filtered by range/module."""
    selected_modules = list(dict.fromkeys(module or REPORT_MODULES))
    invalid_modules = sorted(set(selected_modules) - set(REPORT_MODULES))
    if invalid_modules:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unknown module(s): {', '.join(invalid_modules)}",
        )
    start_date, end_date = _resolve_range(
        start=start, end=end, period_days=period_days
    )

    return ReportsService(db).get_overview(
        shop_id=actor.shop_id,
        period_days=period_days,
        start=start_date,
        end=end_date,
        modules=selected_modules,
    )


@router.get("/export")
def export_report_rows(
    export_type: ExportType = Query(alias="type"),
    export_format: ExportFormat = Query(default="csv", alias="format"),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    period_days: int = Query(default=14, ge=7, le=90),
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> Response:
    """Download a bounded CSV or PDF export for the authenticated shop."""
    if export_type == "audit" and actor.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the shop owner can export the audit trail",
        )

    start_date, end_date = _resolve_range(
        start=start, end=end, period_days=period_days
    )
    result = export_report(
        db,
        export_type=export_type,
        export_format=export_format,
        shop_id=actor.shop_id,
        start=start_date,
        end=end_date,
    )
    row_limit = PDF_ROW_LIMIT if export_format == "pdf" else CSV_ROW_LIMIT
    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}"',
            "X-Export-Rows": str(result.row_count),
            "X-Export-Row-Limit": str(row_limit),
            "X-Export-Truncated": "true" if result.truncated else "false",
        },
    )
