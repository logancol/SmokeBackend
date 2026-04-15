import httpx
from firebase_admin import auth
from typing import Optional, Tuple

from app.config import settings


FIREBASE_AUTH_URL = "https://identitytoolkit.googleapis.com/v1"
SECURE_TOKEN_URL = (
    f"https://securetoken.googleapis.com/v1/token?key={settings.firebase_web_api_key}"
)

IDENTITY_BASE = "https://identitytoolkit.googleapis.com/v1"
TOKEN_BASE    = "https://securetoken.googleapis.com/v1"



async def sign_up(email: str, password: str, display_name: str = None):
    """Create a new Firebase Auth user via the REST API and return ID tokens.

    Future consideration: store a user profile document in Firestore upon
    creation and support OAuth providers (Google, Apple) alongside email/password.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{FIREBASE_AUTH_URL}/accounts:signUp",
            params={"key": settings.firebase_web_api_key},
            json={
                "email": email,
                "password": password,
                "returnSecureToken": True,
            },
        )

    if resp.status_code != 200:
        error_msg = resp.json().get("error", {}).get("message", "Signup failed")
        return None, error_msg

    data = resp.json()

    # Set display name via Admin SDK if provided
    if display_name:
        auth.update_user(data["localId"], display_name=display_name)

    return {
        "uid": data["localId"],
        "email": data["email"],
        "id_token": data["idToken"],
        "refresh_token": data["refreshToken"],
    }, None


async def login(email: str, password: str):
    """Authenticate a user with email/password via the Firebase REST API and return tokens.

    Future consideration: implement refresh-token exchange endpoint so
    clients can obtain new ID tokens without re-entering credentials.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{FIREBASE_AUTH_URL}/accounts:signInWithPassword",
            params={"key": settings.firebase_web_api_key},
            json={
                "email": email,
                "password": password,
                "returnSecureToken": True,
            },
        )

    if resp.status_code != 200:
        error_msg = resp.json().get("error", {}).get("message", "Login failed")
        return None, error_msg

    data = resp.json()

    return {
        "uid": data["localId"],
        "email": data["email"],
        "id_token": data["idToken"],
        "refresh_token": data["refreshToken"],
    }, None



async def refresh(refresh_token: str):
    """Exchange a refresh_token for a new id_token + refresh_token pair.

    This is the key to persistent auth in the VST. The plugin stores
    the refresh_token in the WebView's localStorage. On next launch it
    POSTs here instead of asking for credentials again.

    Firebase's Secure Token API uses form-encoded body (not JSON), and
    returns slightly different field names than the Identity endpoints,
    so we normalise them into our standard AuthResponse shape.

    Ref: https://firebase.google.com/docs/reference/rest/auth#section-refresh-token
    """
    async with httpx.AsyncClient() as client:
        try:
            # NOTE: The Secure Token API expects x-www-form-urlencoded, NOT JSON.
            resp = await client.post(
                f"{TOKEN_BASE}/token",
                params={"key": settings.firebase_web_api_key},
                data={
                    "grant_type":    "refresh_token",
                    "refresh_token": refresh_token,
                },
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
            data = resp.json()

            if resp.status_code != 200:
                fb_msg = data.get("error", {}).get("message", "Token refresh failed")
                return None, _human_readable(fb_msg)

            # Secure Token API returns different field names:
            #   access_token  (= idToken)
            #   refresh_token (may rotate)
            #   expires_in    (string, seconds)
            #   user_id       (= localId)
            #
            # It does NOT return email, so we fetch it from the
            # id token claims if the caller needs it.
            id_token = data["access_token"]
            email = await _get_email_from_token(client, id_token)

            return {
                "id_token":      id_token,
                "refresh_token": data["refresh_token"],
                "expires_in":    int(data.get("expires_in", 3600)),
                "email":         email,
                "uid":           data.get("user_id", ""),
            }, None

        except httpx.RequestError as exc:
            return None, f"Network error: {exc}"


# -----------------------------------------------------------------------
# Internal helpers
# -----------------------------------------------------------------------

async def _get_email_from_token(
    client: httpx.AsyncClient, id_token: str
) -> str:
    """The Secure Token refresh endpoint doesn't return the user's
    email. We call accounts:lookup to retrieve it so the frontend
    can display it without a second round-trip."""
    resp = await client.post(
        f"{IDENTITY_BASE}/accounts:lookup",
        params={"key": settings.firebase_web_api_key},
        json={"idToken": id_token},
    )
    if resp.status_code == 200:
        users = resp.json().get("users", [])
        if users:
            return users[0].get("email", "")
    return ""


def _human_readable(firebase_code: str) -> str:
    """Convert Firebase's ALL_CAPS error codes into user-facing messages.
    Add more mappings as you encounter them in testing."""
    mapping = {
        "EMAIL_EXISTS":             "An account with this email already exists.",
        "EMAIL_NOT_FOUND":          "No account found with this email.",
        "INVALID_PASSWORD":         "Incorrect password.",
        "INVALID_LOGIN_CREDENTIALS":"Incorrect email or password.",
        "USER_DISABLED":            "This account has been disabled.",
        "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Try again later.",
        "TOKEN_EXPIRED":            "Session expired. Please log in again.",
        "INVALID_REFRESH_TOKEN":    "Session expired. Please log in again.",
        "WEAK_PASSWORD":            "Password must be at least 6 characters.",
    }
    return mapping.get(firebase_code, firebase_code)