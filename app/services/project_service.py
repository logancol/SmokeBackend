from datetime import datetime, timezone
from google.cloud.firestore_v1 import FieldFilter

from app.firebase_setup import get_db


async def create_project(
    owner_uid: str,
    name: str,
    description: str = "",
    bpm: int = None,
    key_signature: str = None,
    time_signature: str = None,
):
    """Create a new project document in Firestore with an auto-generated ID.

    Future consideration: add a collaborators array field and create a
    Firestore security rule or backend check to share projects between users.
    """
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()

    project_data = {
        "owner_uid": owner_uid,
        "name": name,
        "description": description or "",
        "bpm": bpm,
        "key_signature": key_signature,
        "time_signature": time_signature,
        "created_at": now,
        "updated_at": now,
    }

    doc_ref = db.collection("projects").document()
    doc_ref.set(project_data)

    return {"id": doc_ref.id, **project_data}


async def get_projects(owner_uid: str):
    """Retrieve all projects owned by a specific user from Firestore.

    Future consideration: add pagination via start_after cursors and
    limit parameters to handle users with many projects efficiently.
    """
    db = get_db()
    docs = (
        db.collection("projects")
        .where(filter=FieldFilter("owner_uid", "==", owner_uid))
        .stream()
    )
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]


async def get_project(project_id: str, owner_uid: str):
    """Fetch a single project by ID and verify the requesting user is the owner.

    Future consideration: implement a permission model that checks a
    collaborators list in addition to direct ownership.
    """
    db = get_db()
    doc = db.collection("projects").document(project_id).get()

    if not doc.exists:
        return None

    data = doc.to_dict()
    if data["owner_uid"] != owner_uid:
        return None

    return {"id": doc.id, **data}


async def update_project(project_id: str, owner_uid: str, updates: dict):
    """Apply a partial update to an existing project document after verifying ownership.

    Future consideration: store an update history sub-collection for
    audit trails and implement optimistic locking with version fields.
    """
    db = get_db()
    doc_ref = db.collection("projects").document(project_id)
    doc = doc_ref.get()

    if not doc.exists:
        return None
    if doc.to_dict()["owner_uid"] != owner_uid:
        return None

    # Strip None values so we only update fields that were actually provided
    clean_updates = {k: v for k, v in updates.items() if v is not None}
    clean_updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    doc_ref.update(clean_updates)

    updated = doc_ref.get()
    return {"id": updated.id, **updated.to_dict()}


async def delete_project(project_id: str, owner_uid: str):
    """Delete a project document from Firestore after verifying ownership.

    Future consideration: cascade-delete all snippets (Firestore docs + Storage blobs)
    associated with this project, possibly via a background task queue.
    """
    db = get_db()
    doc_ref = db.collection("projects").document(project_id)
    doc = doc_ref.get()

    if not doc.exists:
        return False
    if doc.to_dict()["owner_uid"] != owner_uid:
        return False

    doc_ref.delete()
    return True