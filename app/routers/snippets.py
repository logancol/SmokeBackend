from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form

from typing import List
from app.models.schemas import SnippetResponse
from app.services import snippet_service
from app.dependencies import get_current_user


router = APIRouter(prefix="/projects/{project_id}/snippets", tags=["Snippets"])

ALLOWED_CONTENT_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/aiff",
    "audio/x-aiff",
    "audio/flac",
    "audio/ogg",
}

MAX_FILE_SIZE_MB = 50


@router.post("/", response_model=SnippetResponse, status_code=201)
async def upload_snippet(
    project_id: str,
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(""),
    current_user: dict = Depends(get_current_user),
):
    """Upload an audio file as a snippet attached to a specific project.

    Future consideration: run async post-processing (waveform generation,
    duration extraction, format conversion) and enforce per-user storage quotas.
    """
    content_type = file.content_type or "audio/wav"
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {content_type}. Allowed: {', '.join(sorted(ALLOWED_CONTENT_TYPES))}",
        )

    result, error = await snippet_service.upload_snippet(
        project_id=project_id,
        owner_uid=current_user["uid"],
        name=name,
        description=description,
        file=file,
        content_type=content_type,
    )
    if error:
        raise HTTPException(status_code=400, detail=error)
    return result


@router.get("/", response_model=List[SnippetResponse])
async def list_snippets(
    project_id: str, current_user: dict = Depends(get_current_user)
):
    """List all audio snippets belonging to a specific project.

    Future consideration: support filtering by date range, sorting by name
    or upload time, and pagination for projects with many snippets.
    """
    result = await snippet_service.get_snippets(project_id, current_user["uid"])
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@router.get("/{snippet_id}", response_model=SnippetResponse)
async def get_snippet(
    project_id: str,
    snippet_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Retrieve snippet metadata and a time-limited signed download URL for the audio file.

    Future consideration: track download counts and support streaming
    range requests for large files directly through the backend.
    """
    result = await snippet_service.get_snippet(snippet_id, current_user["uid"])
    if not result:
        raise HTTPException(status_code=404, detail="Snippet not found")
    return result


@router.delete("/{snippet_id}", status_code=204)
async def delete_snippet(
    project_id: str,
    snippet_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a snippet's metadata from Firestore and its audio file from Cloud Storage.

    Future consideration: verify the snippet actually belongs to the given
    project_id in the URL path, and implement soft-delete for undo support.
    """
    result = await snippet_service.delete_snippet(snippet_id, current_user["uid"])
    if not result:
        raise HTTPException(status_code=404, detail="Snippet not found")