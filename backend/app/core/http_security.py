from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings


def api_docs_urls(app_env: str) -> tuple[str | None, str | None, str | None]:
    if app_env in {"development", "test"}:
        return "/docs", "/redoc", "/openapi.json"
    return None, None, None


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")
        if settings.app_env not in {"development", "test"}:
            response.headers.setdefault(
                "Content-Security-Policy",
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
            )
        if settings.app_env == "production":
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


class OriginCheckMiddleware(BaseHTTPMiddleware):
    """Reject unsafe cross-site browser requests when an Origin/Referer is sent."""

    async def dispatch(self, request: Request, call_next):
        if (
            settings.csrf_origin_check_enabled
            and request.method in {"POST", "PUT", "PATCH", "DELETE"}
        ):
            allowed_origins = set(settings.cors_origins)
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")

            if origin:
                if origin not in allowed_origins:
                    return JSONResponse(
                        {"detail": "Origin not allowed"}, status_code=403
                    )
            elif referer:
                parsed = urlsplit(referer)
                referer_origin = f"{parsed.scheme}://{parsed.netloc}"
                if referer_origin not in allowed_origins:
                    return JSONResponse(
                        {"detail": "Origin not allowed"}, status_code=403
                    )

        return await call_next(request)
