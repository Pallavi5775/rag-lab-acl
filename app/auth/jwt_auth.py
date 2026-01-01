from fastapi import Request
from jose import jwt, JWTError
import requests
import os
import time
from typing import List, Optional

# ============================================================
# Azure AD / Entra ID Configuration
# ============================================================

TENANT_ID = os.getenv("AZURE_TENANT_ID")
CLIENT_ID = os.getenv("AZURE_CLIENT_ID")

if not TENANT_ID or not CLIENT_ID:
    raise RuntimeError("AZURE_TENANT_ID and AZURE_CLIENT_ID must be set")

ISSUER = f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
AUDIENCE = CLIENT_ID

JWKS_URL = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"

# ============================================================
# JWKS Cache (simple in-memory cache)
# ============================================================

_JWKS_CACHE = {
    "keys": None,
    "fetched_at": 0,
}
_JWKS_TTL_SECONDS = 60 * 60  # 1 hour


def _get_jwks():
    now = time.time()

    if (
        _JWKS_CACHE["keys"] is None
        or now - _JWKS_CACHE["fetched_at"] > _JWKS_TTL_SECONDS
    ):
        resp = requests.get(JWKS_URL, timeout=5)
        resp.raise_for_status()
        _JWKS_CACHE["keys"] = resp.json()
        _JWKS_CACHE["fetched_at"] = now

    return _JWKS_CACHE["keys"]


# ============================================================
# Auth Context
# ============================================================

class AuthError(Exception):
    """Raised when authentication fails"""


class AuthContext:
    def __init__(
        self,
        user_id: str,
        roles: List[str],
        groups: List[str],
    ):
        self.user_id = user_id
        self.roles = roles
        self.groups = groups


# ============================================================
# JWT Verification
# ============================================================

def verify_jwt(request: Request) -> AuthContext:
    """
    Verifies Azure AD JWT access token.
    Attaches auth context to request.state.
    """

    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        raise AuthError("Missing or invalid Authorization header")

    token = auth_header.split(" ", 1)[1]

    try:
        payload = jwt.decode(
            token,
            _get_jwks(),
            algorithms=["RS256"],
            audience=AUDIENCE,
            issuer=ISSUER,
        )
    except JWTError as e:
        raise AuthError(f"Invalid token: {str(e)}")

    # ========================================================
    # Extract identity & authorization claims
    # ========================================================

    user_id: Optional[str] = payload.get("oid")
    if not user_id:
        raise AuthError("Token missing oid claim")

    # Preferred: App Roles (clean, no mapping needed)
    roles: List[str] = payload.get("roles", [])

    # Fallback: Azure AD Groups (GUIDs, optional)
    groups: List[str] = payload.get("groups", [])

    # ========================================================
    # Attach to request context
    # ========================================================

    request.state.user_id = user_id
    request.state.roles = roles
    request.state.groups = groups

    return AuthContext(
        user_id=user_id,
        roles=roles,
        groups=groups,
    )
