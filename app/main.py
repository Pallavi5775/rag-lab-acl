"""
FastAPI Entry Point for Enterprise RAG Platform
Azure Functions Compatible (ASGI)
"""
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import uuid
import time

from app.retrieval.parallel_search import retrieve_parallel
from app.retrieval.reranker import rerank
from app.generation.generator import generate_answer
from app.validation.citation_validator import validate_answer

from app.safe_mode import (
    is_safe_mode_enabled,
    enable_safe_mode,
)




from app.observability.logger import log_event
from app.observability.metrics import (
    citation_coverage,
    validation_pass_rate,
    incident_detected
)

from app.auth.jwt_auth import verify_jwt
from app.observability.appinsights import configure_app_insights


# ============================================================
# App Initialization
# ============================================================

app = FastAPI(
    title="Enterprise Guarded RAG Platform",
    version="1.0.0"
)

configure_app_insights()


# ============================================================
# Middleware
# ============================================================

from fastapi.responses import JSONResponse
from app.auth.jwt_auth import verify_jwt, AuthError
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    public_paths = {
        "/health",
        "/docs",
        "/openapi.json"
    }

    if (
        request.url.path in public_paths
        or request.url.path.startswith("/ingest")
    ):
        return await call_next(request)

    try:
        auth_ctx = verify_jwt(request)
        request.state.roles = auth_ctx.roles
    except AuthError as e:
        return JSONResponse(
            status_code=401,
            content={"detail": str(e)}
        )

    return await call_next(request)






from app.ingest.routes import router as ingest_router

app.include_router(ingest_router)
# ============================================================
# Models
# ============================================================

class QueryRequest(BaseModel):
    question: str
    domain: str
    user_groups: list[str] | None = None


class QueryResponse(BaseModel):
    answer: str
    citations: list[str] | None
    safe_mode: bool
    request_id: str
    confidence: float
    warning: str | None = None


# ============================================================
# Query Endpoint
# ============================================================
def regeneration_prompt(question: str) -> str:
    return f"""
You must answer the question using ONLY the provided sources.

Rules:
- Every factual statement MUST be supported by the sources.
- Cite each claim using chunk IDs.
- If information is insufficient, explicitly say so.

Question:
{question}
"""
MAX_REGEN_ATTEMPTS = 1






@app.post("/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest, http_req: Request):
    import uuid, time
    from datetime import datetime

    request_id = str(uuid.uuid4())
    start_time = time.time()

    # ------------------------------------------------------------
    # AuthZ: Role check from token
    # ------------------------------------------------------------
    roles = http_req.state.roles

    DOMAIN_ROLE_MAP = {
        "finance": "financedomainaccess",
        "legal": "legaldomainaccess",
        "hr": "hrdomainaccess"
    }

    required_role = DOMAIN_ROLE_MAP.get(request.domain)
    if required_role and required_role not in roles:
        raise HTTPException(status_code=403, detail="Access denied")

    log_event("REQUEST", {
        "request_id": request_id,
        "domain": request.domain,
        "path": http_req.url.path,
        "roles": roles
    })

    safe_mode = is_safe_mode_enabled(request.domain)

    # ------------------------------------------------------------
    # Retrieval (RBAC enforced)
    # ------------------------------------------------------------
    candidates = await retrieve_parallel(
        question=request.question,
        user_roles=roles
    )

    if not candidates:
        return QueryResponse(
            answer="No authorized documents found for this query.",
            citations=None,
            safe_mode=safe_mode,
            request_id=request_id,
            confidence=0.0,
            warning="No authorized sources were found for this query."
        )

    # ------------------------------------------------------------
    # Reranking + Generation
    # ------------------------------------------------------------
    top_chunks = rerank(request.question, candidates)

    answer = generate_answer(
        question=request.question,
        chunks=top_chunks
    )

    # ------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------
    validation = validate_answer(
        answer=answer,
        retrieved_chunks=top_chunks,
        domain=request.domain
    )

    citation_coverage(validation["coverage"], request.domain, "v1.0")
    validation_pass_rate(validation["passed"], request.domain)

    action = validation["action"]  # PASS | REGENERATE | BLOCK

    # ------------------------------------------------------------
    # 🔢 Confidence computation (TUCKED HERE)
    # ------------------------------------------------------------
    def compute_confidence(validation: dict, domain: str) -> float:
        base = validation["coverage"]
        domain_penalty = {
            "LEGAL": 0.9,
            "FINANCE": 0.9,
            "HR": 0.95,
            "ENGINEERING": 1.0
        }.get(domain.upper(), 1.0)

        return round(min(base * domain_penalty, 1.0), 2)

    confidence = compute_confidence(validation, request.domain)

    # ------------------------------------------------------------
    # Auto-regeneration (single retry)
    # ------------------------------------------------------------
    if action == "REGENERATE":
        incident_detected("LOW_CONFIDENCE", "MEDIUM", request.domain)

        regen_prompt = f"""
You must answer the question using ONLY the provided sources.

Rules:
- Every factual statement MUST be supported by the sources.
- Cite each claim using chunk IDs.
- If information is insufficient, say so explicitly.

Question:
{request.question}
"""

        regen_answer = generate_answer(
            question=regen_prompt,
            chunks=top_chunks
        )

        regen_validation = validate_answer(
            answer=regen_answer,
            retrieved_chunks=top_chunks,
            domain=request.domain
        )

        if regen_validation["coverage"] >= validation["coverage"]:
            answer = regen_answer
            validation = regen_validation
            action = regen_validation["action"]
            confidence = compute_confidence(validation, request.domain)

    # ------------------------------------------------------------
    # BLOCK → Safe mode
    # ------------------------------------------------------------
    if action == "BLOCK":
        incident_detected("HALLUCINATION", "HIGH", request.domain)
        enable_safe_mode(request.domain)

        return QueryResponse(
            answer="The information could not be verified from authorized documents.",
            citations=None,
            safe_mode=True,
            request_id=request_id,
            confidence=0.0,
            warning="This answer could not be verified and was blocked."
        )

    # ------------------------------------------------------------
    # Warning + safe logging for partial answers
    # ------------------------------------------------------------
    warning = None
    if action == "REGENERATE":
        warning = "This answer is partially supported by sources. Please verify before use."

        log_event("PARTIAL_ANSWER", {
            "request_id": request_id,
            "domain": request.domain,
            "coverage": validation["coverage"],
            "confidence": confidence,
            "citations": answer.get("citations", []),
            "timestamp": datetime.utcnow().isoformat()
        })

    # ------------------------------------------------------------
    # Final response (PASS or REGENERATE)
    # ------------------------------------------------------------
    latency_ms = int((time.time() - start_time) * 1000)

    log_event("RESPONSE", {
        "request_id": request_id,
        "latency_ms": latency_ms,
        "confidence": confidence,
        "action": action,
        "safe_mode": safe_mode
    })

    return QueryResponse(
        answer=answer["text"],
        citations=answer.get("citations"),
        safe_mode=False,
        request_id=request_id,
        confidence=confidence,
        warning=warning
    )


# ============================================================
# Health
# ============================================================

@app.get("/health")
def health():
    return {"status": "ok"}
