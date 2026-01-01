"""
Enterprise-grade Citation Validator for Guarded RAG

Responsibilities:
- Decompose LLM answers into atomic factual claims
- Enforce mandatory citations
- Verify claim ↔ evidence support
- Compute citation coverage
- Apply domain-specific policy thresholds
- Decide PASS / REGENERATE / BLOCK

This file is intentionally self-contained.
"""

from typing import List, Dict, Any
import re
from datetime import datetime


# ============================================================
# Configuration
# ============================================================

DOMAIN_THRESHOLDS = {
    "LEGAL": 0.85,
    "FINANCE": 0.85,
    "HR": 0.80,
    "ENGINEERING": 0.75
}

# Lexical overlap gate (cheap, fast)
LEXICAL_OVERLAP_THRESHOLD = {
    "LEGAL": 0.20,
    "FINANCE": 0.20,
    "HR": 0.15,
    "ENGINEERING": 0.10
}

# Semantic similarity gate
# NOTE: currently heuristic-based (lexical fallback)
SEMANTIC_SIMILARITY_THRESHOLD = {
    "LEGAL": 0.25,
    "FINANCE": 0.25,
    "HR": 0.20,
    "ENGINEERING": 0.15
}


# ============================================================
# Public API
# ============================================================

def validate_answer(
    answer: Dict[str, Any],
    retrieved_chunks: List[Dict[str, Any]],
    domain: str
) -> Dict[str, Any]:

    domain = domain.upper()

    # ---- Extract claims ----
    claims = extract_claims(answer.get("text", ""))

    # Safety: ensure at least one claim
    if not claims:
        claims = [answer.get("text", "")]

    # ---- Normalize citations ----
    citations = normalize_citations(answer.get("citations", []))

    # 🔒 Mandatory citation rule
    if not citations:
        return {
            "passed": False,
            "coverage": 0.0,
            "total_claims": len(claims),
            "supported_claims": 0,
            "failures": ["MISSING_CITATION"],
            "action": "BLOCK"
        }

    supported_claims = 0
    failures = []

    for claim in claims:
        if is_claim_supported(
            claim=claim,
            citations=citations,
            chunks=retrieved_chunks,
            domain=domain
        ):
            supported_claims += 1
        else:
            failures.append("UNSUPPORTED_CLAIM")

    total_claims = max(len(claims), 1)
    coverage = supported_claims / total_claims

    threshold = DOMAIN_THRESHOLDS.get(domain, 0.90)

    return {
        "passed": coverage >= threshold,
        "coverage": round(coverage, 3),
        "total_claims": total_claims,
        "supported_claims": supported_claims,
        "failures": list(set(failures)),
        "action": decision_from_coverage(coverage, threshold)
    }


# ============================================================
# Step 1 — Claim Extraction
# ============================================================

def extract_claims(answer_text: str) -> List[str]:
    """
    Extract atomic factual claims from the answer text.
    Hedged / speculative statements are excluded.
    """

    sentences = re.split(r"[.!?]\s+", answer_text)
    claims = []

    for sentence in sentences:
        s = sentence.strip()
        if not s:
            continue

        if contains_hedging(s):
            continue

        claims.append(s)

    return claims


def contains_hedging(text: str) -> bool:
    hedging_terms = [
        "may", "might", "could", "generally", "typically",
        "often", "usually", "in most cases"
    ]
    text_lower = text.lower()
    return any(term in text_lower for term in hedging_terms)


# ============================================================
# Step 2 — Citation Normalization
# ============================================================

def normalize_citations(citations: List[Any]) -> List[str]:
    """
    Supports:
    - ["chunk_id"]
    - [{"chunk_id": "chunk_id"}]
    """
    normalized = []

    for c in citations:
        if isinstance(c, str):
            normalized.append(c)
        elif isinstance(c, dict) and "chunk_id" in c:
            normalized.append(c["chunk_id"])

    return normalized


# ============================================================
# Step 3 — Claim ↔ Evidence Support
# ============================================================

def is_claim_supported(
    claim: str,
    citations: List[str],
    chunks: List[Dict[str, Any]],
    domain: str
) -> bool:
    """
    A claim is supported if ANY cited chunk:
    - Matches citation ID
    - Passes lexical overlap gate
    - Passes semantic similarity gate
    """

    for chunk in chunks:
        if chunk.get("id") not in citations:
            continue

        content = chunk.get("content", "")
        if not content:
            continue

        # 3.1 Lexical gate
        if lexical_overlap(claim, content) < LEXICAL_OVERLAP_THRESHOLD[domain]:
            continue

        # 3.2 Semantic gate (heuristic for now)
        if semantic_similarity(claim, content) < SEMANTIC_SIMILARITY_THRESHOLD[domain]:
            continue

        return True

    return False


# ============================================================
# Support Functions
# ============================================================

def lexical_overlap(claim: str, text: str) -> float:
    claim_tokens = set(tokenize(claim))
    text_tokens = set(tokenize(text))

    if not claim_tokens:
        return 0.0

    overlap = claim_tokens & text_tokens
    return len(overlap) / len(claim_tokens)


def tokenize(text: str) -> List[str]:
    return re.findall(r"\b\w+\b", text.lower())


def semantic_similarity(claim: str, text: str) -> float:
    """
    Placeholder for embedding-based similarity.
    Currently uses lexical overlap as conservative fallback.
    """
    return lexical_overlap(claim, text)


# ============================================================
# Step 4 — Decision Logic
# ============================================================

def decision_from_coverage(coverage: float, threshold: float) -> str:
    """
    Decide what to do with the answer.
    """

    if coverage < 0.5:
        return "BLOCK"

    if coverage < threshold:
        return "REGENERATE"

    return "PASS"
