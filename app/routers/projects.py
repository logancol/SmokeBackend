from fastapi import APIRouter, HTTPException, Depends
from typing import List

from app.models.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from app.services import project_service
from app.dependencies import get_current_user


router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("/", response_model=ProjectResponse, status_code=201)
async def create_project(
    project: ProjectCreate, current_user: dict = Depends(get_current_user)
):
    """Create a new musical project owned by the authenticated user.

    Future consideration: support adding collaborator UIDs at creation time
    and sending them invite notifications.
    """
    result = await project_service.create_project(
        owner_uid=current_user["uid"],
        name=project.name,
        description=project.description,
        bpm=project.bpm,
        key_signature=project.key_signature,
        time_signature=project.time_signature,
    )
    return result


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(current_user: dict = Depends(get_current_user)):
    """List all projects owned by the authenticated user.

    Future consideration: add pagination, sorting, and filtering parameters,
    and include projects where the user is a collaborator.
    """
    return await project_service.get_projects(current_user["uid"])


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str, current_user: dict = Depends(get_current_user)
):
    """Retrieve a single project by ID if the authenticated user is the owner.

    Future consideration: allow access for collaborators with read-only
    or read-write permissions based on a roles sub-collection.
    """
    result = await project_service.get_project(project_id, current_user["uid"])
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    project: ProjectUpdate,
    current_user: dict = Depends(get_current_user),
):
    """Update fields on an existing project (partial update via PUT).

    Future consideration: emit a real-time event (e.g., via Firestore listeners
    or WebSocket) so collaborators see changes instantly.
    """
    result = await project_service.update_project(
        project_id, current_user["uid"], project.model_dump(exclude_unset=True)
    )
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str, current_user: dict = Depends(get_current_user)
):
    """Delete a project and disassociate it from the user.

    Future consideration: cascade-delete all child snippets and their
    storage blobs, or implement soft-delete with a trash/recovery period.
    """
    result = await project_service.delete_project(project_id, current_user["uid"])
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")