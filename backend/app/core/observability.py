import logging
import time

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.core.metrics import observe_request
from app.core.request_context import (
    REQUEST_ID_HEADER,
    request_id_context,
    sanitized_request_id,
)


request_logger = logging.getLogger("produkan.request")


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Attach a request id, structured request log, and latency metrics."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = sanitized_request_id(request.headers.get(REQUEST_ID_HEADER))
        request.state.request_id = request_id
        token = request_id_context.set(request_id)
        started_at = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            duration_seconds = time.perf_counter() - started_at
            request_logger.exception(
                "Unhandled request error",
                extra={
                    "event": "http_request",
                    "method": request.method,
                    "path": self._route_path(request),
                    "status": 500,
                    "duration_ms": round(duration_seconds * 1000, 2),
                    "request_id": request_id,
                },
            )
            observe_request(
                method=request.method,
                path=self._route_path(request),
                status_code=500,
                duration_seconds=duration_seconds,
            )
            raise
        else:
            duration_seconds = time.perf_counter() - started_at
            path = self._route_path(request)
            response.headers[REQUEST_ID_HEADER] = request_id
            request_logger.info(
                "HTTP request",
                extra={
                    "event": "http_request",
                    "method": request.method,
                    "path": path,
                    "status": response.status_code,
                    "duration_ms": round(duration_seconds * 1000, 2),
                    "request_id": request_id,
                },
            )
            observe_request(
                method=request.method,
                path=path,
                status_code=response.status_code,
                duration_seconds=duration_seconds,
            )
            return response
        finally:
            request_id_context.reset(token)

    @staticmethod
    def _route_path(request: Request) -> str:
        route = request.scope.get("route")
        path = getattr(route, "path", None)
        if isinstance(path, str):
            return path
        return "unmatched"
