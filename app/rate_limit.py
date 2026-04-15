# app/rate_limit.py
from slowapi import Limiter
from slowapi.util import get_remote_address
from fastapi import Request, HTTPException, status
from firebase_admin import auth

from app.models.tiers import Tier, TIER_CONFIG, TierLimits
from app.services import usage_service
from app.config import settings


def _uid_from_request(request: Request) -> str | None:
    """Best-effort decode of the bearer token to extract uid for keying.
    We don't raise here — unauthenticated routes fall back to IP."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        return auth.verify_id_token(header[7:]).get("uid")
    except Exception:
        return None


def user_or_ip_key(request: Request) -> str:
    uid = _uid_from_request(request)
    return f"user:{uid}" if uid else f"ip:{get_remote_address(request)}"


# storage_uri="redis://..." in production so limits are shared across workers
limiter = Limiter(
    key_func=user_or_ip_key,
    storage_uri="memory://",
)


# ---- Dynamic (tier-aware) limit strings ----
# slowapi accepts a callable returning the limit string, evaluated per request.

def _limits_for(request: Request) -> TierLimits:
    uid = _uid_from_request(request)
    if not uid:
        return TIER_CONFIG[Tier.FREE]
    usage = usage_service.get_usage(uid)
    return TIER_CONFIG[Tier(usage.get("tier", Tier.FREE.value))]

def read_limit(request: Request) -> str:
    return f"{_limits_for(request).api_reads_per_minute}/minute"

def write_limit(request: Request) -> str:
    return f"{_limits_for(request).api_writes_per_minute}/minute"

def upload_limit(request: Request) -> str:
    return f"{_limits_for(request).uploads_per_hour}/hour"

def download_limit(request: Request) -> str:
    return f"{_limits_for(request).downloads_per_hour}/hour"