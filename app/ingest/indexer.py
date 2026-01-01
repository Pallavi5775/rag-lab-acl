from azure.search.documents.aio import SearchClient
from azure.core.credentials import AzureKeyCredential
import os
from datetime import datetime

async def index_chunks(chunks: list[dict], index_name: str):
    async with SearchClient(
        endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"),
        index_name=index_name,
        credential=AzureKeyCredential(os.getenv("AZURE_SEARCH_KEY"))
    ) as client:

        docs = []
        for chunk in chunks:
            docs.append({
                "id": chunk["id"],
                "content": chunk["content"],
                "embedding": chunk["embedding"],
                "roles": chunk["roles"],
                "acl": chunk["acl"],
                "document_id": chunk["document_id"],
                "domain": chunk["domain"],
                "source_authority": chunk.get("source_authority", 0.8),
                "timestamp": chunk.get("timestamp"),
                "status": chunk.get("status", "active"),
                "valid_until": chunk.get("valid_until"),
                "chunking_version": chunk["chunking_version"],
                "ingestion_version": chunk["ingestion_version"],
            })

        return await client.upload_documents(documents=docs)
