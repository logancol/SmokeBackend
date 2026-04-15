from enum import Enum
from dataclasses import dataclass, field

class Tier(str, Enum):
    FREE   = "free"
    PRO    = "pro"
    STUDIO = "studio"

@dataclass(frozen=True)
class TierLimits:
    # ---- Hard resource quotas (reset monthly except storage) ----
    max_storage_bytes:        int   # total bytes across all snippets (persistent)
    max_monthly_upload_bytes: int   # sum of uploaded bytes this billing period
    max_monthly_egress_bytes: int   # sum of file_size for every signed URL issued
    max_projects:             int
    max_snippets_per_project: int
    max_snippet_size_bytes:   int   # per-file cap

    # ---- Rate limits (requests) ----
    uploads_per_hour:         int
    downloads_per_hour:       int   # signed-URL generations
    api_reads_per_minute:     int   # list/get endpoints → caps Firestore reads
    api_writes_per_minute:    int   # create/update/delete

    # ---- Commercial ----
    price_usd_month:          float

TIER_CONFIG: dict[Tier, TierLimits] = {
    Tier.FREE: TierLimits(
        max_storage_bytes        = 500  * 1024**2,   # 500 MB
        max_monthly_upload_bytes = 1    * 1024**3,   # 1 GB
        max_monthly_egress_bytes = 2    * 1024**3,   # 2 GB
        max_projects             = 3,
        max_snippets_per_project = 25,
        max_snippet_size_bytes   = 15   * 1024**2,   # 15 MB
        uploads_per_hour         = 20,
        downloads_per_hour       = 60,
        api_reads_per_minute     = 30,
        api_writes_per_minute    = 15,
        price_usd_month          = 0.00,
    ),
    Tier.PRO: TierLimits(
        max_storage_bytes        = 10   * 1024**3,   # 10 GB
        max_monthly_upload_bytes = 20   * 1024**3,   # 20 GB
        max_monthly_egress_bytes = 30   * 1024**3,   # 30 GB
        max_projects             = 50,
        max_snippets_per_project = 200,
        max_snippet_size_bytes   = 50   * 1024**2,   # 50 MB
        uploads_per_hour         = 120,
        downloads_per_hour       = 600,
        api_reads_per_minute     = 120,
        api_writes_per_minute    = 60,
        price_usd_month          = 7.99,
    ),
    Tier.STUDIO: TierLimits(
        max_storage_bytes        = 50   * 1024**3,   # 50 GB
        max_monthly_upload_bytes = 100  * 1024**3,
        max_monthly_egress_bytes = 150  * 1024**3,
        max_projects             = 500,
        max_snippets_per_project = 1000,
        max_snippet_size_bytes   = 100  * 1024**2,   # 100 MB
        uploads_per_hour         = 600,
        downloads_per_hour       = 2000,
        api_reads_per_minute     = 300,
        api_writes_per_minute    = 150,
        price_usd_month          = 19.99,
    ),
}