from azure.search.documents.aio import SearchClient

async def deprecate_old_chunks(
    client: SearchClient,
    document_id: str,
    current_ingestion_version: str
):
    filter_expr = (
        f"document_id eq '{document_id}' "
        f"and ingestion_version ne '{current_ingestion_version}' "
        f"and status eq 'active'"
    )

    results = await client.search(
        search_text="*",
        filter=filter_expr,
        select=["id"]
    )

    to_update = []
    async for doc in results:   # ✅ CORRECT
        to_update.append({
            "id": doc["id"],
            "status": "deprecated"
        })

    if to_update:
        await client.merge_documents(documents=to_update)
