from functools import lru_cache
from typing import Annotated, Any

from fastapi import Header, HTTPException
from supabase import Client, create_client

from .config import settings


@lru_cache(maxsize=1)
def supabase_admin() -> Client:
    if not settings.enable_supabase or not settings.supabase_url or not settings.supabase_key:
        raise RuntimeError("Supabase authentication is not configured")
    return create_client(settings.supabase_url, settings.supabase_key)


def require_user(authorization: Annotated[str | None, Header()] = None) -> Any:
    """Resolve a Supabase access token to a verified user for protected API routes."""
    if not settings.enable_supabase:
        raise HTTPException(
            503,
            {"code": "account_service_unavailable", "message": "Account services are not configured."},
        )
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            401,
            {"code": "sign_in_required", "message": "Sign in before scanning an image."},
        )
    try:
        user = supabase_admin().auth.get_user(token).user
    except Exception as exc:
        raise HTTPException(
            401,
            {"code": "invalid_session", "message": "Your session expired. Sign in again."},
        ) from exc
    if user is None or getattr(user, "is_anonymous", False):
        raise HTTPException(
            401,
            {"code": "invalid_session", "message": "Your session expired. Sign in again."},
        )
    return user
