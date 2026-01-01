"""
Enterprise Embedding Service (Azure OpenAI)

Features:
- Retry with exponential backoff
- Embedding cache
- Drift detection signals
- Azure Cognitive Search ready
"""

from typing import List
import os
import time
import hashlib
import random
import logging
import math
from openai import AzureOpenAI, RateLimitError, APIError

# ============================================================
# Configuration
# ============================================================

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
AZURE_OPENAI_API_VERSION = os.getenv(
    "AZURE_OPENAI_API_VERSION", "2024-02-15-preview"
)

EMBEDDING_MODEL = os.getenv(
    "AZURE_OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-large"
)

MAX_BATCH_SIZE = 16
MAX_TEXT_LENGTH = 8000

MAX_RETRIES = 5
BASE_BACKOFF = 0.5  # seconds

logger = logging.getLogger("rag.embedder")

# ============================================================
# Azure OpenAI Client
# ============================================================

client = AzureOpenAI(
    api_key=AZURE_OPENAI_KEY,
    api_version=AZURE_OPENAI_API_VERSION,
    azure_endpoint=AZURE_OPENAI_ENDPOINT
)

# ============================================================
# Simple Embedding Cache (Replace with Redis in prod)
# ============================================================

_embedding_cache = {}


def _cache_key(text: str) -> str:
    key = f"{EMBEDDING_MODEL}:{text}"
    return hashlib.sha256(key.encode()).hexdigest()


# ============================================================
# Public API
# ============================================================

def embed_text(text: str) -> List[float]:
    text = _sanitize_text(text)
    key = _cache_key(text)

    if key in _embedding_cache:
        logger.info({"stage": "EMBEDDING", "cache_hit": True})
        return _embedding_cache[key]

    embedding = _embed_with_retry([text])[0]
    _embedding_cache[key] = embedding
    return embedding


def embed_batch(texts: List[str]) -> List[List[float]]:
    sanitized = [_sanitize_text(t) for t in texts]
    results = []

    for batch in _chunk_list(sanitized, MAX_BATCH_SIZE):
        embeddings = _embed_with_retry(batch)
        results.extend(embeddings)

    return results


# ============================================================
# Retry + Backoff Core
# ============================================================

def _embed_with_retry(texts: List[str]) -> List[List[float]]:
    attempt = 0

    while True:
        try:
            start = time.time()
            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=texts
            )
            duration_ms = int((time.time() - start) * 1000)

            embeddings = [item.embedding for item in response.data]

            _log_embedding_metrics(embeddings, duration_ms, len(texts))

            return embeddings

        except (RateLimitError, APIError) as e:
            if attempt >= MAX_RETRIES:
                logger.error({"stage": "EMBEDDING", "error": str(e)})
                raise

            backoff = BASE_BACKOFF * (2 ** attempt) + random.uniform(0, 0.1)
            logger.warning({
                "stage": "EMBEDDING",
                "retry": attempt + 1,
                "backoff_s": round(backoff, 2)
            })
            time.sleep(backoff)
            attempt += 1


# ============================================================
# Drift Detection Signals
# ============================================================

def _log_embedding_metrics(
    embeddings: List[List[float]],
    latency_ms: int,
    batch_size: int
):
    if not embeddings:
        return

    norms = [vector_norm(e) for e in embeddings]

    logger.info({
        "stage": "EMBEDDING",
        "model": EMBEDDING_MODEL,
        "batch_size": batch_size,
        "latency_ms": latency_ms,
        "vector_dim": len(embeddings[0]),
        "avg_norm": round(sum(norms) / len(norms), 4),
        "min_norm": round(min(norms), 4),
        "max_norm": round(max(norms), 4)
    })


def vector_norm(vec: List[float]) -> float:
    return math.sqrt(sum(x * x for x in vec))


# ============================================================
# Helpers
# ============================================================

def _sanitize_text(text: str) -> str:
    cleaned = text.replace("\n", " ").strip()
    return cleaned[:MAX_TEXT_LENGTH]


def _chunk_list(items: List[str], size: int) -> List[List[str]]:
    return [items[i:i + size] for i in range(0, len(items), size)]
