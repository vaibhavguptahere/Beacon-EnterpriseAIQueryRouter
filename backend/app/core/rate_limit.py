import time
from typing import Optional
from fastapi import HTTPException, Request, status

from app.core.config import settings


class FixedWindowRateLimiter:
    """In-memory fixed-window rate limiter keyed by client identifier."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, tuple[int, float]] = {}

    def _cleanup(self, now: float) -> None:
        if len(self._buckets) < 500:
            return
        expired = [k for k, (_, reset_at) in self._buckets.items() if reset_at <= now]
        for k in expired:
            del self._buckets[k]

    def check(self, key: str, now: Optional[float] = None) -> tuple[bool, int]:
        current = now if now is not None else time.monotonic()
        self._cleanup(current)

        count, reset_at = self._buckets.get(key, (0, current + self.window_seconds))
        if reset_at <= current:
            count = 0
            reset_at = current + self.window_seconds

        if count >= self.max_requests:
            retry_after = max(1, int(reset_at - current) + 1)
            return False, retry_after

        self._buckets[key] = (count + 1, reset_at)
        return True, 0

    def reset(self) -> None:
        self._buckets.clear()


chat_rate_limiter = FixedWindowRateLimiter(
    max_requests=settings.RATE_LIMIT_MAX_REQUESTS,
    window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
)


def get_client_key(request: Request, user_id: Optional[str] = None) -> str:
    if user_id:
        return f"user:{user_id}"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return f"ip:{forwarded.split(',')[0].strip()}"
    host = request.client.host if request.client else "unknown"
    return f"ip:{host}"


def enforce_chat_rate_limit(request: Request, user_id: Optional[str] = None) -> None:
    key = get_client_key(request, user_id)
    allowed, retry_after = chat_rate_limiter.check(key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again shortly.",
            headers={"Retry-After": str(retry_after)},
        )
