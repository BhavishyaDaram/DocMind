"""Streamlit UI for DocMind.

Set API_URL to use a running FastAPI backend. Leave it unset to run the
backend inside this process (no separate server, e.g. on Streamlit Cloud).
"""
import os
import sys
import uuid
from pathlib import Path

import httpx
import streamlit as st
from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1] / "backend"

st.set_page_config(page_title="DocMind", page_icon="📄", layout="wide")
load_dotenv(BACKEND / ".env")
try:
    for key, value in st.secrets.items():
        os.environ[key] = str(value)
except FileNotFoundError:
    pass


@st.cache_resource(show_spinner="Starting DocMind...")
def get_client():
    url = os.getenv("API_URL")
    if url:
        return httpx.Client(base_url=url.rstrip("/"), timeout=180)

    storage = BACKEND / "storage"
    storage.mkdir(exist_ok=True)
    os.environ.setdefault("AUTO_CREATE_TABLES", "true")
    # Force absolute paths so it works from any working directory.
    os.environ["DATABASE_URL"] = f"sqlite:///{storage / 'streamlit.db'}"
    os.environ["CHROMA_DIR"] = str(storage / "streamlit_chroma")
    os.environ["UPLOAD_DIR"] = str(storage / "streamlit_uploads")
    sys.path.insert(0, str(BACKEND))

    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app, raise_server_exceptions=False)
    client.__enter__()  # runs the startup hooks
    return client


def api(method, path, **kwargs):
    """Call the backend. Shows the error and returns None on failure."""
    try:
        response = get_client().request(method, path, **kwargs)
    except httpx.HTTPError as exc:
        st.error(f"Cannot reach the backend: {exc}")
        return None
    if response.is_error:
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError):
            message = f"Request failed ({response.status_code})."
        st.error(message)
        return None
    return response.json() if response.content else True


def show_sources(chunks):
    with st.expander(f"Sources ({len(chunks)})"):
        for c in chunks:
            used = " (cited)" if c["cited"] else ""
            st.markdown(f"**[{c['rank']}] {c['source']}, page {c['page_number']}**{used}")
            st.text(c["text"])


state = st.session_state
state.setdefault("session_id", uuid.uuid4().hex)
state.setdefault("messages", [])

meta = api("GET", "/api/meta")
if meta is None:
    st.stop()

with st.sidebar:
    st.title("DocMind")
    files = st.file_uploader("Add PDFs", type="pdf", accept_multiple_files=True)
    if st.button("Index PDFs", type="primary", disabled=not files):
        with st.spinner("Indexing..."):
            payload = [("files", (f.name, f.getvalue(), "application/pdf")) for f in files]
            result = api("POST", "/api/documents", files=payload)
        for r in (result or {}).get("results", []):
            if r["status"] == "failed" or r["error"]:
                st.error(f"{r['filename']}: {r['error']}")
            else:
                st.success(f"{r['filename']}: {r['status']}")

    docs = api("GET", "/api/documents") or []
    ready = {d["id"]: d for d in docs if d.get("status") == "ready"}

    # Deployment diagnostics: helps identify why chat is unavailable.
    with st.expander("Deployment Diagnostics"):
        st.write({
            "backend_connected": meta is not None,
            "gemini_configured": meta.get("llm_configured"),
            "indexed_documents": len(ready),
            "retrieval_modes": meta.get("retrieval_modes"),
            "database_url": os.getenv("DATABASE_URL", "backend default"),
            "chroma_dir": os.getenv("CHROMA_DIR", "backend default"),
            "api_url_configured": bool(os.getenv("API_URL")),
        })

    selected = st.multiselect(
        "Search in", list(ready), format_func=lambda i: ready[i]["filename"],
        placeholder="All documents",
    )
    modes = meta["retrieval_modes"]
    mode = st.selectbox("Retrieval mode", modes, index=modes.index(meta["default_mode"]))
    top_k = st.slider("Passages to retrieve", 1, 10, meta["top_k"])

    if docs:
        with st.expander("Manage documents"):
            for d in docs:
                left, right = st.columns([4, 1])
                left.write(f"{d['filename']} ({d['status']})")
                if right.button("🗑", key=d["id"], help=f"Delete {d['filename']}"):
                    if api("DELETE", f"/api/documents/{d['id']}"):
                        st.rerun()
    if st.button("Clear chat"):
        state.messages = []
        st.rerun()

st.header("Ask your documents")
if not meta["llm_configured"]:
    st.warning("GEMINI_API_KEY is not set, so questions cannot be answered yet.")
if not ready:
    st.info("Add a PDF in the sidebar, then select Index PDFs.")

for m in state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["text"])
        if m.get("sources"):
            show_sources(m["sources"])

question = st.chat_input("Ask a question about your PDFs", disabled=not ready, max_chars=2000)
if question:
    st.chat_message("user").markdown(question)
    with st.spinner("Searching your documents..."):
        data = api("POST", "/api/query", json={
            "question": question, "document_ids": selected or None, "mode": mode,
            "top_k": top_k, "session_id": state.session_id,
        })
    if data:
        state.messages += [
            {"role": "user", "text": question},
            {"role": "assistant", "text": data["answer"], "sources": data["retrieved"]},
        ]
        st.rerun()
