from pydantic import BaseModel
from typing import Optional

class SignUpRequest(BaseModel):
    """Payload for creating a new user account via email and password.

    Future consideration: add fields for profile photo URL or
    federated identity provider tokens (Google, Apple).
    """
    email: str
    password: str
    display_name: Optional[str] = None


class LoginRequest(BaseModel):
    """Payload for authenticating an existing user.

    Future consideration: support refresh-token-based re-authentication
    so clients don't need to store passwords.
    """
    email: str
    password: str


class RefreshRequest(BaseModel):
    """Payload for refreshing authenticated user credential
    """
    refresh_token: str


class AuthResponse(BaseModel):
    """Returned after successful signup or login with all tokens needed by clients.

    Future consideration: include token expiry timestamp so clients
    can proactively refresh before expiration.
    """
    uid: str
    email: str
    id_token: str
    refresh_token: str


class UserResponse(BaseModel):
    """Public-facing user profile information.

    Future consideration: add avatar_url, instrument list, or bio
    for richer user profiles.
    """
    uid: str
    email: str
    display_name: Optional[str] = None


# ──────────────────────────── Projects ────────────────────────────


class ProjectCreate(BaseModel):
    """Payload for creating a new musical project.

    Future consideration: add fields like genre tags, collaborator UIDs,
    or a template_id to clone from existing project structures.
    """
    name: str
    description: Optional[str] = ""
    bpm: Optional[int] = None
    key_signature: Optional[str] = None
    time_signature: Optional[str] = None


class ProjectUpdate(BaseModel):
    """Payload for partially updating an existing project.

    Future consideration: add a version/etag field for optimistic
    concurrency control when multiple clients edit simultaneously.
    """
    name: Optional[str] = None
    description: Optional[str] = None
    bpm: Optional[int] = None
    key_signature: Optional[str] = None
    time_signature: Optional[str] = None


class ProjectResponse(BaseModel):
    """Full project representation returned to clients.

    Future consideration: include a snippet_count field or nested
    list of recent snippets to reduce round-trips from clients.
    """
    id: str
    name: str
    description: str
    bpm: Optional[int] = None
    key_signature: Optional[str] = None
    time_signature: Optional[str] = None
    owner_uid: str
    created_at: str
    updated_at: str


# ──────────────────────────── Snippets ────────────────────────────


class SnippetResponse(BaseModel):
    """Full snippet metadata returned to clients, optionally including a download URL.

    Future consideration: add waveform_data, duration_seconds, sample_rate,
    and channel_count fields derived from server-side audio analysis.
    """
    id: str
    project_id: str
    name: str
    description: str
    file_path: str
    file_size: int
    content_type: str
    download_url: Optional[str] = None
    uploaded_by: str
    created_at: str
    sample_rate: Optional[int] = None