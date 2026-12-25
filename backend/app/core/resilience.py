import asyncio
import logging
import time
from typing import Any, Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

_TRANSIENT_EXC_NAMES = {
    "APIConnectionError",
    "APITimeoutError",
    "RateLimitError",
    "InternalServerError",
    "ServiceRequestError",
    "ServiceResponseError",
    "ConnectError",
    "ReadTimeout",
    "TimeoutException",
}


def is_transient_error(exc: Exception) -> bool:
    if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
        return True
    if type(exc).__name__ in _TRANSIENT_EXC_NAMES:
        return True
    status_code = getattr(exc, "status_code", None)
    if status_code in (429, 502, 503, 504):
        return True
    return False


def retry_sync(
    fn: Callable[[], T],
    retries: int = 2,
    base_delay: float = 0.2,
    max_delay: float = 2.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    last_exc: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt > retries or not is_transient_error(exc):
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            logger.warning(
                "Retrying transient failure (attempt %d/%d): %s",
                attempt,
                retries,
                type(exc).__name__,
            )
            sleep_fn(delay)
    raise last_exc  # pragma: no cover


async def retry_async(
    fn: Callable[[], Any],
    retries: int = 2,
    base_delay: float = 0.2,
    max_delay: float = 2.0,
    sleep_fn: Callable[[float], Any] = asyncio.sleep,
):
    last_exc: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            return await fn()
        except Exception as exc:
            last_exc = exc
            if attempt > retries or not is_transient_error(exc):
                raise
            delay = min(max_delay, base_delay * (2 ** (attempt - 1)))
            logger.warning(
                "Retrying transient async failure (attempt %d/%d): %s",
                attempt,
                retries,
                type(exc).__name__,
            )
            await sleep_fn(delay)
    raise last_exc  # pragma: no cover
