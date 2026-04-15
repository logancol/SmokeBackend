from fastapi import APIRouter, Depends
from app.dependencies import get_current_user_with_limits

router = APIRouter(prefix="/usage", tags=["Usage"])

@router.get("/")
async def my_usage(current_user: dict = Depends(get_current_user_with_limits)):
    """Let the mobile app / VST render a quota bar and pre-empt 402 errors."""
    l = current_user["limits"]
    u = current_user["usage"]
    return {
        "tier": current_user["tier"],
        "period": u["period"],
        "storage": {"used": u["storage_bytes"], "limit": l.max_storage_bytes},
        "monthly_upload": {"used": u["monthly_upload_bytes"], "limit": l.max_monthly_upload_bytes},
        "monthly_egress": {"used": u["monthly_egress_bytes"], "limit": l.max_monthly_egress_bytes},
        "projects": {"used": u["project_count"], "limit": l.max_projects},
    }