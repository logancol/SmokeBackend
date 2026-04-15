from fastapi import APIRouter, HTTPException, Depends

from app.models.schemas import SignUpRequest, LoginRequest, AuthResponse, UserResponse, RefreshRequest
from app.services import auth_service
from app.dependencies import get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse, status_code=201)
async def signup(request: SignUpRequest):
    """Register a new user with email/password and return authentication tokens.

    Future consideration: trigger a welcome email or create a default
    starter project automatically upon signup.
    """
    result, error = await auth_service.sign_up(
        email=request.email,
        password=request.password,
        display_name=request.display_name,
    )
    if error:
        raise HTTPException(status_code=400, detail=error)
    return result


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    """Authenticate an existing user and return fresh ID and refresh tokens.

    Future consideration: implement rate limiting on this endpoint and
    support multi-factor authentication flows.
    """
    result, error = await auth_service.login(
        email=request.email,
        password=request.password,
    )
    if error:
        raise HTTPException(status_code=401, detail=error)
    return result


@router.post("/refresh", response_model=AuthResponse)
async def refresh(request: RefreshRequest):
    """Exchange a long-lived refresh_token for a fresh id_token.

    Called automatically by the VST and mobile app on startup so the
    user doesn't have to re-enter credentials. Also called proactively
    ~60s before the current id_token expires.

    This proxies Firebase's Secure Token API — we don't expose the
    Firebase API key to the client; it stays server-side."""
    result, error = await auth_service.refresh(
        refresh_token=request.refresh_token,
    )
    if error:
        raise HTTPException(status_code=401, detail=error)
    return result


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return {
        "uid": current_user["uid"],
        "email": current_user.get("email", ""),
        "display_name": current_user.get("name"),
    }