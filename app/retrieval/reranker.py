"""
Reranker for RAG Retrieval

Responsibilities:
- Score retrieved chunks
- Combine semantic relevance, authority, freshness
- Return Top-N highest quality chunks
"""

from typing import List, Dict
from datetime import datetime
import math

from app.ingest.embedder import embed_text
from app.observability.logger import log_event


# ============================================================
# Configuration
# ============================================================

TOP_N_FINAL = 5

WEIGHTS = {
    "semantic": 0.6,
    "authority": 0.25,
    "freshness": 0.15
}

FRESHNESS_HALF_LIFE_DAYS = 365  # decay after 1 year


# ============================================================
# Public API
# ============================================================

def rerank(
    question: str,
    candidates: List[Dict]
) -> List[Dict]:
    """
    Rerank retrieved candidates and return Top-N.
    """

    query_embedding = embed_text(question)

    scored = []
    for c in candidates:
        score = _score_candidate(query_embedding, c)
        c["final_score"] = score
        scored.append(c)

    scored.sort(key=lambda x: x["final_score"], reverse=True)

    top_chunks = scored[:TOP_N_FINAL]

    log_event(
        stage="RERANKING",
        data={
            "input_candidates": len(candidates),
            "output_chunks": len(top_chunks),
            "top_score": round(top_chunks[0]["final_score"], 4)
            if top_chunks else None
        }
    )

    return top_chunks


# ============================================================
# Scoring Logic
# ============================================================

def _score_candidate(
    query_embedding: List[float],
    chunk: Dict
) -> float:
    semantic = chunk.get("score", 0.0)
    authority = chunk.get("source_authority", 0.5)
    freshness = _freshness_score(chunk.get("timestamp"))

    final_score = (
        WEIGHTS["semantic"] * semantic +
        WEIGHTS["authority"] * authority +
        WEIGHTS["freshness"] * freshness
    )

    return round(final_score, 4)


def _freshness_score(timestamp: str | None) -> float:
    """
    Exponential decay freshness score.
    """
    if not timestamp:
        return 0.5

    try:
        doc_time = datetime.fromisoformat(timestamp)
    except Exception:
        return 0.5

    days_old = (datetime.utcnow() - doc_time).days
    decay = math.exp(-days_old / FRESHNESS_HALF_LIFE_DAYS)
    return round(decay, 4)
