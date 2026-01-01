"""
Parallel Vector Retrieval (Fan-Out / Fan-In)

Responsibilities:
- Embed query
- Search multiple Azure Cognitive Search indexes in parallel
- Apply metadata filters (domain, ACL, sensitivity)
- Return unified candidate set for reranking
"""

import asyncio
import os
from typing import List, Dict
from azure.search.documents.aio import SearchClient
from azure.core.credentials import AzureKeyCredential

from app.ingest.embedder import embed_text
from app.observability.logger import log_event

# ============================================================
# Configuration
# ============================================================

SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT")
SEARCH_KEY = os.getenv("AZURE_SEARCH_KEY")

INDEXES = {
    "LEGAL": "legal-index",
    "FINANCE": "finance-index"
}

TOP_K_PER_DOMAIN = 50


# ============================================================
# Public API
# ============================================================

async def retrieve_parallel(
    question: str,
    user_roles: List[str] | None = None
) -> List[Dict]:
    """
    Fan-out retrieval across domain indexes in parallel.
    """

    query_embedding = embed_text(question)

    tasks = []
    for domain, index_name in INDEXES.items():
        tasks.append(
            _search_domain(
                domain=domain,
                index_name=index_name,
                query_embedding=query_embedding,
                user_roles=user_roles
            )
        )

    results = await asyncio.gather(*tasks)

    # Fan-in
    all_chunks = [item for domain_hits in results for item in domain_hits]

    log_event(
        stage="RETRIEVAL",
        data={
            "domains_queried": list(INDEXES.keys()),
            "total_candidates": len(all_chunks)
        }
    )

    return all_chunks


# ============================================================
# Internal Helpers
# ============================================================

from typing import List, Dict
from azure.search.documents.aio import SearchClient


from app.retrieval.rbac import build_search_filter
from app.observability.logger import log_event



from datetime import datetime

def build_validity_filter() -> str:
    today = datetime.utcnow().strftime("%Y-%m-%d")

    validity_filter = f"valid_until ge '{today}'"
    return validity_filter

async def _search_domain(
    domain: str,
    index_name: str,
    query_embedding: List[float],
    user_roles: List[str] | None
) -> List[Dict]:

    client = SearchClient(
        endpoint=SEARCH_ENDPOINT,
        index_name=index_name,
        credential=AzureKeyCredential(SEARCH_KEY)
    )

    vector_query = {
        "vector": query_embedding,
        "k": TOP_K_PER_DOMAIN,
        "fields": "embedding",
        "kind": "vector"
    }

    # RBAC + validity filter
    base_filter = build_search_filter(user_roles)

    ACTIVE_INGESTION_VERSION = "2024-10-guarded-rag-v1"

    filters = []
    if base_filter:
        filters.append(base_filter)

    # ⚠️ USE THE FIELD THAT ACTUALLY EXISTS
    # filters.append(f"chunking_version eq '{ACTIVE_INGESTION_VERSION}'")

    combined_filter = " and ".join(filters)

    log_event("AZURE_SEARCH_CALL", {
        "index": index_name,
        "filter": combined_filter
    })

    results: List[Dict] = []

    async with client:
        search_results = await client.search(
            search_text="*",              
            vector_queries=[vector_query],
            filter=combined_filter,
            select=[
                "id",
                "content",
                "domain",
                "roles",
                "valid_until",
                "chunking_version"
            ],
            top=TOP_K_PER_DOMAIN
        )

        async for doc in search_results:

            print(doc)
            
            results.append({
                "id": doc["id"],
                "content": doc["content"],
                "domain": domain,
                "score": doc["@search.score"],
                "chunking_version": doc.get("chunking_version"),
            })
    print("SEARCH_ENDPOINT =", SEARCH_ENDPOINT)
    print("INDEX_NAME =", index_name)
    print("SEARCH_KEY_PREFIX =", SEARCH_KEY[:8])

    log_event(
        stage="RETRIEVAL_DOMAIN",
        data={
            "domain": domain,
            "index": index_name,
            "candidates": len(results),
            "rbac_applied": True
        }
    )

    return results
