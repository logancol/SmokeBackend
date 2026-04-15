import os
import uuid
from datetime import datetime, timezone, timedelta
from google.cloud.firestore_v1 import FieldFilter

from app.firebase_setup import get_db, get_bucket


async def upload_snippet(
    project_id: str,
    owner_uid: str,
    name: str,
    description: str,
    file,
    content_type: str,
):
    """Upload an audio file to Cloud Storage and store its metadata in Firestore.

    Future consideration: stream the upload instead of reading fully into memory,
    enforce per-user storage quotas, and extract audio metadata (duration, sample rate).
    """
    MAX_FILE_SIZE_MB = 50

    db = get_db()
    bucket = get_bucket()

    # Verify the project exists and belongs to this user
    project_doc = db.collection("projects").document(project_id).get()
    if not project_doc.exists:
        return None, "Project not found"
    if project_doc.to_dict()["owner_uid"] != owner_uid:
        return None, "Access denied"

    # Build a unique storage path
    file_ext = os.path.splitext(file.filename)[1] if file.filename else ".wav"
    storage_path = f"snippets/{owner_uid}/{project_id}/{uuid.uuid4().hex}{file_ext}"

    # Read file into memory and upload (acceptable for MVP file sizes)

    # Reject uploading files with size exceeding 50 MB

    await file.seek(0, 2)  # Move to end
    file_size = file.file.tell()
    await file.seek(0)  # Reset

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        return None, "File size too large"
    
    file_content = await file.read()
    file_size = len(file_content)

    # Redundant check in case the seek check for size doesn't work
    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        return None, "File size too large"

    blob = bucket.blob(storage_path)
    blob.upload_from_string(file_content, content_type=content_type)

    # Write metadata to Firestore
    now = datetime.now(timezone.utc).isoformat()
    snippet_data = {
        "project_id": project_id,
        "name": name,
        "description": description or "",
        "file_path": storage_path,
        "file_size": file_size,
        "content_type": content_type,
        "uploaded_by": owner_uid,
        "created_at": now,
    }

    doc_ref = db.collection("snippets").document()
    doc_ref.set(snippet_data)

    return {"id": doc_ref.id, **snippet_data}, None


async def get_snippets(project_id: str, owner_uid: str):
    """List all snippet metadata documents belonging to a given project.

    Future consideration: add pagination support and optionally return
    short-lived download URLs for each snippet in the list response.
    """
    db = get_db()

    # Verify project ownership
    project_doc = db.collection("projects").document(project_id).get()
    if not project_doc.exists:
        return None
    if project_doc.to_dict()["owner_uid"] != owner_uid:
        return None

    docs = (
        db.collection("snippets")
        .where(filter=FieldFilter("project_id", "==", project_id))
        .stream()
    )
    return [{"id": doc.id, **doc.to_dict()} for doc in docs]


async def get_snippet(snippet_id: str, owner_uid: str):
    """Retrieve snippet metadata and generate a 1-hour signed download URL for the file.

    Future consideration: make URL expiration configurable and support
    generating upload URLs so clients can upload directly to Storage.
    """
    db = get_db()
    bucket = get_bucket()

    doc = db.collection("snippets").document(snippet_id).get()
    if not doc.exists:
        return None

    data = doc.to_dict()

    # Verify ownership through the parent project
    project_doc = db.collection("projects").document(data["project_id"]).get()
    if not project_doc.exists or project_doc.to_dict()["owner_uid"] != owner_uid:
        return None

    # Generate a time-limited signed URL
    blob = bucket.blob(data["file_path"])
    download_url = blob.generate_signed_url(
        version="v4",
        expiration=timedelta(hours=1),
        method="GET",
    )

    return {"id": doc.id, **data, "download_url": download_url}


async def delete_snippet(snippet_id: str, owner_uid: str):
    """Delete a snippet's Firestore document and its corresponding Cloud Storage blob.

    Future consideration: implement soft-delete with a TTL for recovery,
    and emit an event for analytics or quota recalculation.
    """
    db = get_db()
    bucket = get_bucket()

    doc = db.collection("snippets").document(snippet_id).get()
    if not doc.exists:
        return False

    data = doc.to_dict()

    # Verify ownership through the parent project
    project_doc = db.collection("projects").document(data["project_id"]).get()
    if not project_doc.exists or project_doc.to_dict()["owner_uid"] != owner_uid:
        return False

    # Delete the blob from storage
    blob = bucket.blob(data["file_path"])
    if blob.exists():
        blob.delete()

    # Delete the Firestore document
    db.collection("snippets").document(snippet_id).delete()
    return True