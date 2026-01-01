"""
Guarded Answer Generation using Azure OpenAI

Responsibilities:
- Construct strict, context-only prompt
- Invoke Azure OpenAI chat model
- Force citation-aware answers
- Return structured output for validation
"""

from typing import List, Dict
import os
import time
import logging
from openai import AzureOpenAI

from app.observability.logger import log_event

# ============================================================
# Configuration
# ============================================================

AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY")
AZURE_OPENAI_API_VERSION = os.getenv(
    "AZURE_OPENAI_API_VERSION", "2024-02-15-preview"
)

CHAT_MODEL = os.getenv("AZURE_OPENAI_CHAT_MODEL", "gpt-4o")

MAX_TOKENS = 500
TEMPERATURE = 0.0  # critical for hallucination control

logger = logging.getLogger("rag.generator")

# ============================================================
# Azure OpenAI Client
# ============================================================

client = AzureOpenAI(
    api_key=AZURE_OPENAI_KEY,
    api_version=AZURE_OPENAI_API_VERSION,
    azure_endpoint=AZURE_OPENAI_ENDPOINT
)

# ============================================================
# Public API
# ============================================================

def generate_answer(
    question: str,
    chunks: List[Dict]
) -> Dict:
    """
    Generate a guarded, citation-aware answer.

    Args:
        question: User question
        chunks: Top-N retrieved chunks after reranking

    Returns:
        {
            "text": str,
            "citations": [chunk_id, ...]
        }
    """

    if not chunks:
        return {
            "text": "Information not found in the provided documents.",
            "citations": []
        }

    system_prompt = _build_system_prompt()
    user_prompt = _build_user_prompt(question, chunks)

    start = time.time()
    response = client.chat.completions.create(
        model=CHAT_MODEL,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )
    latency_ms = int((time.time() - start) * 1000)

    content = response.choices[0].message.content.strip()

    answer_text, citations = _parse_response(content)

    log_event(
        stage="GENERATION",
        data={
            "latency_ms": latency_ms,
            "chunks_used": len(chunks),
            "citations_returned": len(citations)
        }
    )

    return {
        "text": answer_text,
        "citations": citations
    }

# ============================================================
# Prompt Construction
# ============================================================

def _build_system_prompt() -> str:
    """
    Strict system prompt to prevent hallucinations.
    """
    return (
        "You are a compliance-grade AI assistant.\n"
        "Rules:\n"
        "1. Answer ONLY using the provided source excerpts.\n"
        "2. Do NOT use prior knowledge.\n"
        "3. Every factual claim MUST be cited.\n"
        "4. If the answer is not fully supported, say exactly:\n"
        "   'Information not found in the provided documents.'\n"
        "5. Use the citation format: [chunk_id]\n"
    )


def _build_user_prompt(question: str, chunks: List[Dict]) -> str:
    """
    Build prompt with explicitly labeled evidence.
    """
    context_blocks = []

    for c in chunks:
        context_blocks.append(
            f"[{c['id']}]\n{c['content']}"
        )

    context = "\n\n".join(context_blocks)

    return (
        f"QUESTION:\n{question}\n\n"
        f"SOURCES:\n{context}\n\n"
        "ANSWER (with citations):"
    )

# ============================================================
# Response Parsing
# ============================================================

def _parse_response(content: str) -> tuple[str, List[str]]:
    """
    Extract answer text and cited chunk IDs.
    """

    citations = []
    words = content.split()

    for w in words:
        if w.startswith("[") and w.endswith("]"):
            citations.append(w.strip("[]"))

    citations = list(set(citations))

    return content, citations





