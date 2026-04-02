from fastapi import APIRouter

router = APIRouter(prefix="/projects")

@router.get("/")
def get_projects():
    return [{"id": 1, "name": "My Project"}]