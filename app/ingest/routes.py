from datetime import datetime, timedelta
import os
from fastapi import APIRouter
from typing import List

from app.ingest.chunker import chunk
from app.ingest.classifier import classify_domain
from app.ingest.deprecate import deprecate_old_chunks
from app.ingest.embedder import embed_text
from app.ingest.indexer import index_chunks
from app.ingest.pii_masker import mask_pii
from azure.search.documents.aio import SearchClient
from azure.core.credentials import AzureKeyCredential
router = APIRouter()

INGESTION_VERSION = "2024-10-guarded-rag-v1"


def get_default_authority(domain: str) -> float:
    return {
        "LEGAL": 0.95,
        "FINANCE": 0.85,
        "HR": 0.80,
        "ENGINEERING": 0.70
    }.get(domain.upper(), 0.70)

ACL_TO_ROLE = {
    "Legal_Counsel": "legaldomainaccess",
    "Finance_Team": "financedomainaccess",

}

DOMAIN_ROLE_MAP = {
    "LEGAL": "legaldomainaccess",
    "FINANCE": "financedomainaccess",

}

def get_authority(domain: str, doc: dict) -> float:
    if "source_authority" in doc:
        return float(doc["source_authority"])

    doc_type = doc.get("doc_type")
    if doc_type:
        return {
            "contract": 0.95,
            "amendment": 0.93,
            "policy": 0.85,
            "guideline": 0.75,
            "disclaimer": 0.60
        }.get(doc_type, get_default_authority(domain))

    return get_default_authority(domain)


@router.post("/ingest/documents")
async def ingest_documents(documents: List[dict]):
    indexed_docs = []

    for doc in documents:
        raw_text = doc["content"]
        acl = doc.get("acl", [])

        masked_text, pii_types = mask_pii(raw_text)
        domain = classify_domain(masked_text).upper()

        roles = [
            ACL_TO_ROLE[a]
            for a in acl
            if a in ACL_TO_ROLE
        ]

        if not roles:
            roles = [DOMAIN_ROLE_MAP[domain]]

        text_chunks = chunk(masked_text, domain)

        source_authority = get_authority(domain, doc)
        timestamp = doc.get(
            "timestamp",
            datetime.utcnow().strftime("%Y-%m-%d")
        )
        valid_until = (
            datetime.utcnow() + timedelta(days=730)
        ).strftime("%Y-%m-%d")

        chunks = []
        for i, c in enumerate(text_chunks):
            chunks.append({
                "id": f"{doc['id']}_c{i}",
                "document_id": doc["id"],
                "content": c,
                "domain": domain,
                "acl": acl,
                "roles": roles,
                "source_authority": source_authority,
                "timestamp": timestamp,
                "status": "active",
                "valid_until": valid_until,
                "chunking_version": "v1.0",
                "ingestion_version": INGESTION_VERSION,
                "embedding": embed_text(c)
            })

        index_name = (
            "legal-index" if domain == "LEGAL"
            else "finance-index" if domain == "FINANCE"
            else "engineering-index"
        )

        async with SearchClient(
            endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
            index_name=index_name,
            credential=AzureKeyCredential(os.getenv("AZURE_SEARCH_KEY"))
        ) as client:

            await deprecate_old_chunks(
                client,
                document_id=doc["id"],
                current_ingestion_version=INGESTION_VERSION
            )

            await index_chunks(chunks, index_name)   # 🔥 MUST BE AWAITED

        indexed_docs.append({
            "document_id": doc["id"],
            "domain": domain,
            "chunks": len(chunks),
            "roles": roles
        })

    return {
        "status": "success",
        "indexed_documents": indexed_docs
    }
