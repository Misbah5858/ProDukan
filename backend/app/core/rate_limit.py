import logging
import math
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import HTTPException, Request, status

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RateLimitRule:
    limit: int
    window_seconds: int


@dataclass(frozen=True)
class ScopeLimits:
    ip: RateLimitRule
    email: RateLimitRule | None = None


class InMemoryRateLimiter:
    """Fixed-window limiter. One process only; see docs/rate-limiting.md."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._checks_since_sweep = 0

    def check(self, key: str, rule: RateLimitRule) -> int | None:
        now = time.monotonic()
        cutoff = now - rule.window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= rule.limit:
                return max(1, math.ceil(events[0] + rule.window_seconds - now))
            events.append(now)
            self._checks_since_sweep += 1
            if self._checks_since_sweep >= 1024:
                self._sweep(now)
            return None

    def _sweep(self, now: float) -> None:
        max_window = max(
            settings.rate_limit_login_email_window_seconds,
            settings.rate_limit_signup_email_window_seconds,
            settings.rate_limit_login_ip_window_seconds,
            settings.rate_limit_signup_ip_window_seconds,
            settings.rate_limit_complete_ip_window_seconds,
            settings.rate_limit_refresh_ip_window_seconds,
            settings.rate_limit_google_ip_window_seconds,
        )
        cutoff = now - max_window
        for key in list(self._events):
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if not events:
                del self._events[key]
        self._checks_since_sweep = 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()
            self._checks_since_sweep = 0


rate_limiter = InMemoryRateLimiter()


def reset_rate_limits() -> None:
    rate_limiter.reset()


def get_client_ip(request: Request) -> str:
    # Cloudflare sets CF-Connecting-IP; the nginx proxy appends X-Forwarded-For.
    cloudflare_ip = request.headers.get("cf-connecting-ip")
    if cloudflare_ip:
        return cloudflare_ip.strip()
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"


def _scope_limits(scope: str) -> ScopeLimits:
    if scope == "login":
        return ScopeLimits(
            ip=RateLimitRule(
                settings.rate_limit_login_ip_limit,
                settings.rate_limit_login_ip_window_seconds,
            ),
            email=RateLimitRule(
                settings.rate_limit_login_email_limit,
                settings.rate_limit_login_email_window_seconds,
            ),
        )
    if scope == "signup":
        return ScopeLimits(
            ip=RateLimitRule(
                settings.rate_limit_signup_ip_limit,
                settings.rate_limit_signup_ip_window_seconds,
            ),
            email=RateLimitRule(
                settings.rate_limit_signup_email_limit,
                settings.rate_limit_signup_email_window_seconds,
            ),
        )
    if scope == "complete":
        return ScopeLimits(
            ip=RateLimitRule(
                settings.rate_limit_complete_ip_limit,
                settings.rate_limit_complete_ip_window_seconds,
            )
        )
    if scope == "google":
        return ScopeLimits(
            ip=RateLimitRule(
                settings.rate_limit_google_ip_limit,
                settings.rate_limit_google_ip_window_seconds,
            )
        )
    if scope == "refresh":
        return ScopeLimits(
            ip=RateLimitRule(
                settings.rate_limit_refresh_ip_limit,
                settings.rate_limit_refresh_ip_window_seconds,
            )
        )
    raise ValueError(f"Unknown rate-limit scope: {scope}")


def enforce_rate_limit(
    request: Request, *, scope: str, email: str | None = None
) -> None:
    if not settings.rate_limit_enabled:
        return

    limits = _scope_limits(scope)
    checks: list[tuple[str, RateLimitRule]] = [
        (f"{scope}:ip:{get_client_ip(request)}", limits.ip)
    ]
    if email and limits.email:
        checks.append((f"{scope}:email:{email.strip().lower()}", limits.email))

    for key, rule in checks:
        retry_after = rate_limiter.check(key, rule)
        if retry_after is not None:
            logger.warning("rate limit exceeded scope=%s", scope)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )
