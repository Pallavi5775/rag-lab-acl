"""
Metrics Emitter for Enterprise RAG Platform

Purpose:
- Emit structured metrics for all critical RAG stages
- Enable drift detection, alerts, and audits via Azure Monitor
- Keep metrics separate from business logic

Design principles:
- Metrics are low-cardinality
- Metrics are stage-specific
- Metrics are immutable and append-only
"""

import logging
from typing import Optional, Dict
from datetime import datetime

logger = logging.getLogger("rag.metrics")


# ============================================================
# Core Metric Emitter
# ============================================================

def emit_metric(
    name: str,
    value: float,
    stage: str,
    dimensions: Optional[Dict] = None
):
    """
    Emit a single metric datapoint.

    Args:
        name: Metric name (e.g., citation_coverage)
        value: Numeric value
        stage: Pipeline stage (INGESTION, RETRIEVAL, VALIDATION, etc.)
        dimensions: Additional metadata (domain, version, index, etc.)
    """

    payload = {
        "metric_name": name,
        "metric_value": value,
        "stage": stage,
        "timestamp": datetime.utcnow().isoformat()
    }

    if dimensions:
        payload.update(dimensions)

    logger.info(payload)


# ============================================================
# Stage-Specific Metric Helpers
# ============================================================

# ----------------------------
# Embedding Metrics
# ----------------------------

def embedding_latency_ms(latency_ms: int, model: str):
    emit_metric(
        name="embedding_latency_ms",
        value=latency_ms,
        stage="EMBEDDING",
        dimensions={
            "model": model
        }
    )


def embedding_vector_norm(avg_norm: float, model: str):
    emit_metric(
        name="embedding_avg_norm",
        value=avg_norm,
        stage="EMBEDDING",
        dimensions={
            "model": model
        }
    )


# ----------------------------
# Retrieval Metrics
# ----------------------------

def retrieval_candidate_count(
    count: int,
    domain: str,
    index_name: str
):
    emit_metric(
        name="retrieval_candidate_count",
        value=count,
        stage="RETRIEVAL",
        dimensions={
            "domain": domain,
            "index": index_name
        }
    )


def retrieval_latency_ms(latency_ms: int, domain: str):
    emit_metric(
        name="retrieval_latency_ms",
        value=latency_ms,
        stage="RETRIEVAL",
        dimensions={
            "domain": domain
        }
    )


# ----------------------------
# Reranker Metrics
# ----------------------------

def reranker_top_score(score: float):
    emit_metric(
        name="reranker_top_score",
        value=score,
        stage="RERANKING"
    )


def reranker_input_output(
    input_count: int,
    output_count: int
):
    emit_metric(
        name="reranker_input_count",
        value=input_count,
        stage="RERANKING"
    )
    emit_metric(
        name="reranker_output_count",
        value=output_count,
        stage="RERANKING"
    )


# ----------------------------
# Validation Metrics (MOST IMPORTANT)
# ----------------------------

def citation_coverage(
    coverage: float,
    domain: str,
    chunking_version: str
):
    emit_metric(
        name="citation_coverage",
        value=coverage,
        stage="VALIDATION",
        dimensions={
            "domain": domain,
            "chunking_version": chunking_version
        }
    )


def unsupported_claims_count(
    count: int,
    domain: str
):
    emit_metric(
        name="unsupported_claims",
        value=count,
        stage="VALIDATION",
        dimensions={
            "domain": domain
        }
    )


def validation_pass_rate(
    passed: bool,
    domain: str
):
    emit_metric(
        name="validation_pass",
        value=1 if passed else 0,
        stage="VALIDATION",
        dimensions={
            "domain": domain
        }
    )


# ----------------------------
# Safe Mode Metrics
# ----------------------------

def safe_mode_toggle(
    enabled: bool,
    domain: Optional[str] = None
):
    emit_metric(
        name="safe_mode_enabled",
        value=1 if enabled else 0,
        stage="SAFETY",
        dimensions={
            "domain": domain or "GLOBAL"
        }
    )


# ============================================================
# Incident-Level Metrics
# ============================================================

def incident_detected(
    incident_type: str,
    severity: str,
    domain: Optional[str] = None
):
    emit_metric(
        name="incident_detected",
        value=1,
        stage="INCIDENT",
        dimensions={
            "type": incident_type,
            "severity": severity,
            "domain": domain or "UNKNOWN"
        }
    )
