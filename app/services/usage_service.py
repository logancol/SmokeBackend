from datetime import datetime, timezone
from google.cloud import firestore
from fastapi import HTTPException, status

from app.firebase_setup import get_db
from app.models.tiers import Tier, TierLimits, TIER_CONFIG


def _current_period() -> str:
    """Monthly billing bucket key, e.g. '2025-03'."""
    return datetime.now(timezone.utc).strftime("%Y-%m")


def _empty_usage(tier: Tier) -> dict:
    return {
        "tier": tier.value,
        "period": _current_period(),
        # persistent
        "storage_bytes": 0,
        "project_count": 0,
        # monthly-reset
        "monthly_upload_bytes": 0,
        "monthly_egress_bytes": 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _usage_ref(uid: str):
    return get_db().collection("usage").document(uid)


def get_usage(uid: str) -> dict:
    """Read (and lazily roll over) a user's usage doc. Creates it on first use."""
    snap = _usage_ref(uid).get()
    if not snap.exists:
        doc = _empty_usage(Tier.FREE)
        _usage_ref(uid).set(doc)
        return doc

    doc = snap.to_dict()
    if doc.get("period") != _current_period():
        # New billing month → reset monthly counters, keep persistent ones.
        doc["period"] = _current_period()
        doc["monthly_upload_bytes"] = 0
        doc["monthly_egress_bytes"] = 0
        _usage_ref(uid).set(doc)
    return doc


def get_limits(uid: str) -> tuple[dict, TierLimits]:
    usage = get_usage(uid)
    tier = Tier(usage.get("tier", Tier.FREE.value))
    return usage, TIER_CONFIG[tier]


class QuotaExceeded(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=detail,
        )


# ──────────────────────── Transactional reservations ────────────────────────
# Every function below runs inside a Firestore transaction so two concurrent
# uploads from the VST + mobile app can't both sneak under the cap.

def reserve_upload(uid: str, file_size: int) -> None:
    """Atomically check storage + monthly-upload quota and add file_size.
    Raises QuotaExceeded if either cap would be crossed. Call BEFORE
    touching Cloud Storage; call release_upload() if the upload later fails."""
    db = get_db()
    _, limits = get_limits(uid)  # also performs monthly rollover
    ref = _usage_ref(uid)

    @firestore.transactional
    def txn(transaction):
        snap = ref.get(transaction=transaction)
        doc = snap.to_dict()

        new_storage = doc["storage_bytes"] + file_size
        new_upload  = doc["monthly_upload_bytes"] + file_size

        if file_size > limits.max_snippet_size_bytes:
            raise QuotaExceeded(
                f"File exceeds per-snippet limit of "
                f"{limits.max_snippet_size_bytes // 1024**2} MB for your plan."
            )
        if new_storage > limits.max_storage_bytes:
            raise QuotaExceeded(
                f"Storage quota exceeded "
                f"({doc['storage_bytes']}/{limits.max_storage_bytes} bytes used). "
                f"Delete snippets or upgrade your plan."
            )
        if new_upload > limits.max_monthly_upload_bytes:
            raise QuotaExceeded(
                "Monthly upload quota exceeded. Resets on the 1st, or upgrade."
            )

        transaction.update(ref, {
            "storage_bytes":        new_storage,
            "monthly_upload_bytes": new_upload,
            "updated_at":           datetime.now(timezone.utc).isoformat(),
        })

    txn(db.transaction())


def release_upload(uid: str, file_size: int) -> None:
    """Roll back a reservation if the actual GCS upload failed."""
    _usage_ref(uid).update({
        "storage_bytes":        firestore.Increment(-file_size),
        "monthly_upload_bytes": firestore.Increment(-file_size),
    })


def record_delete(uid: str, file_size: int) -> None:
    """Free storage after a snippet blob is deleted."""
    _usage_ref(uid).update({
        "storage_bytes": firestore.Increment(-file_size),
        "updated_at":    datetime.now(timezone.utc).isoformat(),
    })


def reserve_egress(uid: str, file_size: int) -> None:
    """Charge projected egress BEFORE issuing a signed download URL.
    We can't meter the actual bytes served by GCS on a signed URL, so we
    pessimistically assume the full file is downloaded each time a URL is
    generated. Combined with short URL TTLs this bounds worst-case egress."""
    db = get_db()
    _, limits = get_limits(uid)
    ref = _usage_ref(uid)

    @firestore.transactional
    def txn(transaction):
        snap = ref.get(transaction=transaction)
        doc = snap.to_dict()
        new_egress = doc["monthly_egress_bytes"] + file_size
        if new_egress > limits.max_monthly_egress_bytes:
            raise QuotaExceeded(
                "Monthly download/egress quota exceeded. "
                "Resets on the 1st, or upgrade your plan."
            )
        transaction.update(ref, {
            "monthly_egress_bytes": new_egress,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })

    txn(db.transaction())


def reserve_project(uid: str) -> None:
    db = get_db()
    _, limits = get_limits(uid)
    ref = _usage_ref(uid)

    @firestore.transactional
    def txn(transaction):
        snap = ref.get(transaction=transaction)
        doc = snap.to_dict()
        if doc["project_count"] + 1 > limits.max_projects:
            raise QuotaExceeded(
                f"Project limit ({limits.max_projects}) reached for your plan."
            )
        transaction.update(ref, {
            "project_count": doc["project_count"] + 1,
        })

    txn(db.transaction())


def release_project(uid: str) -> None:
    _usage_ref(uid).update({"project_count": firestore.Increment(-1)})


def check_snippet_count(project_id: str, limits: TierLimits) -> None:
    """Cheap aggregation-count query to cap snippets per project."""
    db = get_db()
    from google.cloud.firestore_v1 import FieldFilter
    agg = (
        db.collection("snippets")
        .where(filter=FieldFilter("project_id", "==", project_id))
        .count()
        .get()
    )
    count = agg[0][0].value
    if count >= limits.max_snippets_per_project:
        raise QuotaExceeded(
            f"Snippet limit ({limits.max_snippets_per_project}) reached "
            f"for this project on your plan."
        )


def set_tier(uid: str, tier: Tier) -> None:
    """Called by your billing webhook (Stripe etc.) after payment/cancellation."""
    _usage_ref(uid).set({"tier": tier.value}, merge=True)