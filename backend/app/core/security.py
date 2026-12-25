import logging
from typing import Optional
from fastapi import Header, HTTPException, status
from supabase import Client, create_client

from app.core.config import settings

logger = logging.getLogger(__name__)


def extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization or not isinstance(authorization, str):
        return None
    parts = authorization.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1] or None


def create_supabase_client() -> Optional[Client]:
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        return None
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


def verify_bearer_token(
    authorization: Optional[str],
    client_factory=None,
) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Validate a Supabase Bearer JWT.
    Returns (user_id, token, error_reason).
    """
    token = extract_bearer_token(authorization)
    if not token:
        return None, None, None

    db_client = (
        client_factory(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
        if client_factory
        else create_supabase_client()
    )
    if not db_client:
        return None, token, "Authentication service is not configured"

    try:
        user_resp = db_client.auth.get_user(token)
        if user_resp and user_resp.user:
            return str(user_resp.user.id), token, None
        return None, token, "Invalid or expired token"
    except Exception as exc:
        logger.warning("Auth verification failed: %s", type(exc).__name__)
        return None, token, "Invalid or expired token"


async def require_authenticated_user(
    authorization: Optional[str] = Header(None),
) -> tuple[str, str]:
    """FastAPI dependency enforcing a valid Supabase Bearer JWT."""
    user_id, token, error = verify_bearer_token(authorization)
    if not user_id or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error or "Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id, token
