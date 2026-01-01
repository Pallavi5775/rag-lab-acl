"""
Structured Logger for Enterprise RAG Platform

Purpose:
- Emit structured, queryable logs
- Feed Azure Application Insights / Log Analytics
- Support incident investigation & audits

Design principles:
- JSON-only logs
- Low-cardinality fields
- Explicit pipeline stages
"""

import logging
import json
from datetime import datetime
from typing import Dict, Any


# ============================================================
# Logger Setup
# ============================================================

logger = logging.getLogger("rag")
logger.setLevel(logging.INFO)

# Avoid duplicate handlers (important in reloads / uvicorn)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


# ============================================================
# Public Logging API
# ============================================================

def log_event(
    stage: str,
    data: Dict[str, Any]
):
    """
    Emit a structured log event.

    Args:
        stage: Pipeline stage (REQUEST, RETRIEVAL, RERANKING, VALIDATION, etc.)
        data: Dictionary of event-specific fields

    Example:
        log_event(
            stage="RETRIEVAL",
            data={
                "domains_queried": ["LEGAL", "ENGINEERING"],
                "total_candidates": 12
            }
        )
    """

    payload = {
        "timestamp": datetime.utcnow().isoformat(),
        "stage": stage
    }

    # Merge event-specific fields
    payload.update(data)

    # Emit as JSON string (best for Azure Monitor)
    logger.info(json.dumps(payload))
