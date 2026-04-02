from fastapi import APIRouter

router = APIRouter(prefix="/snippets")

@router.get("/")
def get_snippets():
    return []