import json
import logging
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings
from app.core.request_context import current_request_id


_EXTRA_FIELDS = (
    "event",
    "method",
    "path",
    "status",
    "duration_ms",
    "request_id",
)


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per log record, including the request id."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", "") or current_request_id()
        if request_id:
            payload["request_id"] = request_id
        for field in _EXTRA_FIELDS:
            if field == "request_id":
                continue
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, separators=(",", ":"), default=str)


def configure_logging() -> None:
    """Attach the JSON formatter to the application logger.

    Tests keep their own capture handlers, so this is skipped under APP_ENV=test.
    """
    if settings.app_env == "test":
        return

    logger = logging.getLogger("produkan")
    logger.setLevel(logging.INFO)
    if any(getattr(handler, "_produkan_json", False) for handler in logger.handlers):
        return

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler._produkan_json = True
    logger.addHandler(handler)
    logger.propagate = False
