import streamlit as st
import requests
from auth import login_device_flow
import os

FASTAPI_BASE ="http://localhost:8000"


st.set_page_config(page_title="Enterprise RAG", layout="centered")

st.title("🔐 Enterprise RAG Login")

# Session state
if "access_token" not in st.session_state:
    st.session_state.access_token = None


# ---------- LOGIN ----------
if not st.session_state.access_token:
    st.subheader("Login with Azure")

    if st.button("Login"):
        app, flow = login_device_flow()

        st.info(flow["message"])  # shows device code + URL

        result = app.acquire_token_by_device_flow(flow)

        if "access_token" in result:
            st.session_state.access_token = result["access_token"]
            st.success("Login successful")
            st.rerun()
        else:
            st.error("Login failed")
            st.json(result)

    st.stop()


# ---------- AUTHENTICATED UI ----------
st.success("You are logged in")

st.success("You are logged in")

# 🔍 DEBUG: Inspect Azure AD token (TEMPORARY)
# import jwt
# decoded = jwt.decode(
#     st.session_state.access_token,
#     options={"verify_signature": False}
# )
# st.subheader("🔎 Decoded Access Token (Debug)")
# st.json(decoded)

question = st.text_input("Ask a question")
domain = st.selectbox("Domain", ["legal", "finance", "hr"])

if st.button("Query"):
    headers = {
        "Authorization": f"Bearer {st.session_state.access_token}"
    }

    payload = {
        "question": question,
        "domain": domain
    }

    resp = requests.post(
        f"{FASTAPI_BASE}/query",
        json=payload,
        headers=headers
    )

    if resp.status_code == 200:
        st.json(resp.json())
    else:
        st.error(f"Error {resp.status_code}")
        st.text(resp.text)


# ---------- LOGOUT ----------
if st.button("Logout"):
    st.session_state.clear()
    st.rerun()
