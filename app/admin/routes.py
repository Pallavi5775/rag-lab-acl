from fastapi import APIRouter, Request, HTTPException
from app.safe_mode import disable_safe_mode
from app.observability.logger import log_event

router = APIRouter(prefix="/admin", tags=["admin"])

ADMIN_GROUP = "AI_PLATFORM_ADMINS"

@router.post("/safe-mode/disable")
def disable_safe_mode_endpoint(domain: str, request: Request):
    groups = request.state.groups

    if ADMIN_GROUP not in groups:
        raise HTTPException(status_code=403, detail="Admin access required")

    disable_safe_mode(domain)

    log_event(
        stage="ADMIN_ACTION",
        data={
            "action": "DISABLE_SAFE_MODE",
            "domain": domain,
            "admin": request.state.user
        }
    )

    return {
        "status": "safe_mode_disabled",
        "domain": domain
    }
