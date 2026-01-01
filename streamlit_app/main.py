import streamlit as st
import requests
import json
from pypdf import PdfReader
import uuid

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Enterprise RAG Console",
    layout="wide"
)

st.title("📚 Enterprise RAG Admin Console")

# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

mode = st.sidebar.radio(
    "Choose Action",
    ["Ingest Documents", "Query RAG"]
)

st.sidebar.markdown("---")
st.sidebar.caption("FastAPI Backend: " + API_BASE)

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------

def extract_text_from_pdf(file) -> str:
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    return text


def ingest_documents(docs):
    resp = requests.post(
        f"{API_BASE}/ingest/documents",
        json=docs
    )
    return resp

import msal
import os


def query_rag(question, domain):

    TENANT_ID = os.getenv("AZURE_TENANT_ID")
    CLIENT_ID = os.getenv("AZURE_CLIENT_ID")

    authority = f"https://login.microsoftonline.com/{TENANT_ID}"

    app = msal.PublicClientApplication(
        CLIENT_ID,
        authority=authority
    )

    result = app.acquire_token_interactive(
        scopes=[f"api://{CLIENT_ID}/.default"]
    )

    ACCESS_TOKEN = result["access_token"]
    payload = {
        "question": question,
        "domain": domain
    }

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}"
    }

    return requests.post(
        f"{API_BASE}/query",
        json=payload,
        headers=headers
    )


# ---------------------------------------------------------
# INGEST MODE
# ---------------------------------------------------------

if mode == "Ingest Documents":
    st.header("📥 Ingest / Re-Ingest Documents")

    ingest_type = st.radio(
        "Choose input type",
        ["JSON File", "PDF File"]
    )

    acl = st.multiselect(
        "Assign ACL (Azure AD groups)",
        [
            "Legal_Counsel",
            "Finance_Team",
            "HR_Admin",
            "Engineering_Team",
            "Platform_Admin"
        ]
    )

    if ingest_type == "JSON File":
        uploaded = st.file_uploader(
            "Upload JSON file",
            type=["json"]
        )

        if uploaded and st.button("Ingest JSON"):
            docs = json.load(uploaded)
            for d in docs:
                d.setdefault("acl", acl)

            with st.spinner("Ingesting documents..."):
                resp = ingest_documents(docs)

            if resp.ok:
                st.success("Documents ingested successfully")
                st.json(resp.json())
            else:
                st.error(resp.text)

    else:  # PDF
        uploaded = st.file_uploader(
            "Upload PDF file",
            type=["pdf"]
        )

        doc_id = st.text_input(
            "Document ID",
            value=f"pdf_{uuid.uuid4().hex[:8]}"
        )

        if uploaded and st.button("Ingest PDF"):
            text = extract_text_from_pdf(uploaded)

            docs = [{
                "id": doc_id,
                "content": text,
                "acl": acl
            }]

            with st.spinner("Extracting and ingesting PDF..."):
                resp = ingest_documents(docs)

            if resp.ok:
                st.success("PDF ingested successfully")
                st.json(resp.json())
            else:
                st.error(resp.text)


