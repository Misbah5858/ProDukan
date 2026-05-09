import secrets

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.v1.endpoints.health import readiness_response
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.metrics import render_metrics
from app.core.observability import ObservabilityMiddleware
from app.core.request_context import REQUEST_ID_HEADER
from app.core.http_security import (
    OriginCheckMiddleware,
    SecurityHeadersMiddleware,
    api_docs_urls,
)


configure_logging()

docs_url, redoc_url, openapi_url = api_docs_urls(settings.app_env)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url=docs_url,
    redoc_url=redoc_url,
    openapi_url=openapi_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
    max_age=600,
    expose_headers=[REQUEST_ID_HEADER],
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts
)
app.add_middleware(OriginCheckMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(ObservabilityMiddleware)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    return {"service": settings.app_name, "status": "ok"}


@app.get("/health/live", tags=["health"])
def health_live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
def health_ready() -> Response:
    return readiness_response()


@app.get("/metrics", tags=["ops"])
def metrics(request: Request) -> Response:
    if settings.metrics_token:
        authorization = request.headers.get("authorization", "")
        token = (
            authorization[7:]
            if authorization.lower().startswith("bearer ")
            else request.headers.get("x-metrics-token", "")
        )
        if not secrets.compare_digest(token, settings.metrics_token):
            raise HTTPException(status_code=404, detail="Not Found")
    elif settings.app_env == "production":
        raise HTTPException(status_code=404, detail="Not Found")

    return Response(
        content=render_metrics(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


app.include_router(api_router, prefix=settings.api_v1_prefix)
