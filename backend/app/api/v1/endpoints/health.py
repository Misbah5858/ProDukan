from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.health import database_ready


router = APIRouter()


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


def readiness_response() -> JSONResponse:
    if not database_ready():
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "unavailable"},
        )
    return JSONResponse(content={"status": "ready", "database": "ok"})


@router.get("/ready")
def ready() -> JSONResponse:
    return readiness_response()
