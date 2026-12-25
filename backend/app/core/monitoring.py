import logging
from typing import Any, Optional

from app.core.config import settings
from app.core.logging import redact_value

logger = logging.getLogger(__name__)

_SENSITIVE_HEADERS = {"authorization", "cookie", "set-cookie", "x-api-key"}


def scrub_sentry_event(event: dict[str, Any], hint: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """
    Strip sensitive enterprise queries, request bodies, auth headers, cookies,
    and user PII before sending an event to Sentry.
    """
    if not isinstance(event, dict):
        return event

    req = event.get("request")
    if isinstance(req, dict):
        if "data" in req:
            req["data"] = "[REDACTED]"
        if "cookies" in req:
            req["cookies"] = "[REDACTED]"
        if "query_string" in req:
            req["query_string"] = "[REDACTED]"
        headers = req.get("headers")
        if isinstance(headers, dict):
            req["headers"] = {
                k: ("[REDACTED]" if k.lower() in _SENSITIVE_HEADERS else v)
                for k, v in headers.items()
            }

    user = event.get("user")
    if isinstance(user, dict):
        user.pop("email", None)
        user.pop("ip_address", None)

    if "extra" in event and isinstance(event["extra"], dict):
        event["extra"] = redact_value(event["extra"])

    return event


def init_sentry() -> bool:
    """Initialize Sentry only when SENTRY_DSN is configured."""
    if not settings.SENTRY_DSN:
        return False

    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.SENTRY_ENVIRONMENT,
            traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
            data_collection={
                "user_info": False,
                "cookies": False,
                "http_headers": False,
                "http_bodies": [],
                "url_query_params": False,
                "gen_ai": {"inputs": False, "outputs": False},
                "stack_frame_variables": False,
            },
            before_send=scrub_sentry_event,
        )
        logger.info("Sentry monitoring initialized (environment=%s)", settings.SENTRY_ENVIRONMENT)
        return True
    except Exception as exc:
        logger.warning("Failed to initialize Sentry: %s", type(exc).__name__)
        return False
