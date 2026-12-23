"""DocuMind Streamlit UI using the FastAPI-backed pipeline."""
import os
import sys
import uuid
from pathlib import Path
from datetime import datetime

import httpx
import streamlit as st
from dotenv import load_dotenv


# ---------------- Page configuration ----------------

st.set_page_config(
    page_title="DocuMind · Chat with your documents",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed",
)

BACKEND = Path(__file__).resolve().parents[1] / "backend"

load_dotenv(BACKEND / ".env")

try:
    for key, value in st.secrets.items():
        os.environ[key] = str(value)
except Exception:
    pass


# ---------------- Backend setup ----------------

@st.cache_resource(show_spinner="Starting DocMind...")
def get_client():
    api_url = os.getenv("API_URL")

    if api_url:
        return httpx.Client(
            base_url=api_url.rstrip("/"),
            timeout=180,
        )

    storage = BACKEND / "storage"
    storage.mkdir(exist_ok=True)

    os.environ.setdefault("AUTO_CREATE_TABLES", "true")

    os.environ["DATABASE_URL"] = (
        f"sqlite:///{storage / 'streamlit.db'}"
    )

    os.environ["CHROMA_DIR"] = str(
        storage / "streamlit_chroma"
    )

    os.environ["UPLOAD_DIR"] = str(
        storage / "streamlit_uploads"
    )

    sys.path.insert(0, str(BACKEND))

    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    client.__enter__()

    return client


def api(method, path, **kwargs):
    try:
        response = get_client().request(
            method, path, **kwargs
        )
    except httpx.HTTPError as exc:
        st.error(f"Cannot reach the backend: {exc}")
        return None

    if response.is_error:
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = f"Request failed ({response.status_code})."

        st.error(message)
        return None

    if not response.content:
        return True

    try:
        return response.json()
    except ValueError:
        return True


# ---------------- Suggested questions ----------------

SUGGESTIONS = [
    ("📝", "Summarise the key points"),
    ("🧭", "What are the main topics covered?"),
    ("🔢", "List important dates, numbers or names"),
    ("💡", "What conclusions or recommendations are made?"),
]


# ---------------- Premium UI styling ----------------

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        --bg: #0e1016;
        --surface: #161a24;
        --surface-2: #1d2230;
        --border: #272d3f;
        --accent: #8b93f8;
        --accent-2: #67d4c4;
        --accent-soft: rgba(139,147,248,0.12);
        --text: #e6e9f2;
        --muted: #8f97ad;
        --ok: #6fcf97;
        --bad: #eb8b8b;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
        color: var(--text);
    }

    .stApp {
        background:
            radial-gradient(
                700px 380px at 15% -8%,
                rgba(139,147,248,0.16),
                transparent 60%
            ),
            radial-gradient(
                600px 360px at 95% 8%,
                rgba(103,212,196,0.09),
                transparent 60%
            ),
            var(--bg) !important;
    }

    [data-testid="stHeader"] {
        background: transparent !important;
    }

    footer {
        visibility: hidden;
    }

    .block-container {
        max-width: 820px;
        padding-top: 2.2rem;
        padding-bottom: 6rem;
    }

    [data-testid="stSidebar"] {
        background: var(--surface) !important;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: var(--text);
    }

    .side-brand {
        font-weight: 700;
        font-size: 1.2rem;
    }

    .side-status {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.78rem;
        color: var(--ok);
        margin-top: 0.35rem;
    }

    .side-status .dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: currentColor;
    }

    .side-label {
        font-size: 0.7rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: var(--muted);
        margin: 0.3rem 0 0.5rem 0;
    }

    .hero {
        text-align: center;
        margin: 0.5rem 0 1.8rem 0;
    }

    .logo {
        width: 62px;
        height: 62px;
        margin: 0 auto 1rem auto;
        border-radius: 18px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.9rem;
        font-weight: 800;
        color: #d5d8ff;
        background: linear-gradient(
            135deg,
            rgba(139,147,248,0.30),
            rgba(103,212,196,0.22)
        );
        border: 1px solid rgba(139,147,248,0.35);
        box-shadow: 0 10px 30px rgba(139,147,248,0.18);
    }

    .hero-title {
        font-size: clamp(2rem, 5vw, 2.9rem);
        font-weight: 800;
        letter-spacing: -0.03em;
        line-height: 1.1;
        background: linear-gradient(
            120deg,
            #ffffff 0%,
            #c4c9ff 55%,
            #9fe6da 100%
        );
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    .hero-sub {
        color: var(--muted);
        font-size: 0.98rem;
        margin-top: 0.55rem;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: linear-gradient(
            180deg,
            rgba(139,147,248,0.07),
            rgba(139,147,248,0.02)
        ), var(--surface) !important;
        border: 1px solid var(--border) !important;
        border-radius: 18px !important;
    }

    .card-title {
        font-weight: 700;
        font-size: 1.05rem;
        margin-bottom: 0.15rem;
    }

    .card-desc {
        color: var(--muted);
        font-size: 0.85rem;
        margin-bottom: 0.9rem;
    }

    [data-testid="stFileUploaderDropzone"] {
        background: rgba(139,147,248,0.05) !important;
        border: 1.5px dashed rgba(139,147,248,0.45) !important;
        border-radius: 14px !important;
        padding: 1.5rem !important;
        transition: all 0.2s;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        background: rgba(139,147,248,0.10) !important;
        border-color: var(--accent) !important;
    }

    [data-testid="stFileUploaderDropzone"] button {
        color: var(--text) !important;
    }

    .section-label {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--muted);
        margin: 1.6rem 0 0.7rem 0;
        text-align: center;
    }

    .stButton > button,
    .stDownloadButton > button {
        background: linear-gradient(
            135deg, #8b93f8, #6f78ea
        ) !important;
        color: #fff !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        transition: all 0.18s !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 22px rgba(139,147,248,0.3);
    }

    [data-testid="stChatMessage"] {
        background: var(--surface) !important;
        border: 1px solid var(--border);
        border-radius: 16px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.4rem;
    }

    [data-testid="stChatMessage"]:has(
        [data-testid="stChatMessageAvatarUser"]
    ) {
        background: linear-gradient(
            135deg,
            rgba(139,147,248,0.16),
            rgba(139,147,248,0.07)
        ) !important;
        border-color: rgba(139,147,248,0.3);
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li {
        color: var(--text);
        line-height: 1.75;
    }

    [data-testid="stChatInput"] {
        background: var(--surface) !important;
        border: 1px solid var(--border) !important;
        border-radius: 16px !important;
    }

    [data-testid="stChatInput"]:focus-within {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 3px rgba(139,147,248,0.15);
    }

    [data-testid="stChatInput"] textarea {
        color: var(--text) !important;
    }

    [data-testid="stChatMessageAvatarAssistant"] {
        background: linear-gradient(
            135deg, #8b93f8, #67d4c4
        ) !important;
    }

    [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--border) !important;
        border-radius: 12px;
    }

    hr {
        border-top: 1px solid var(--border) !important;
    }

    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }

    ::-webkit-scrollbar-thumb {
        background: var(--border);
        border-radius: 3px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------- Session state ----------------

state = st.session_state

state.setdefault("session_id", uuid.uuid4().hex)
state.setdefault("messages", [])
state.setdefault("pending_query", None)


# ---------------- Export conversation ----------------

def export_chat_md() -> str:
    lines = [
        f"# DocuMind conversation — "
        f"{datetime.now():%Y-%m-%d %H:%M}\n"
    ]

    for message in state.messages:
        who = (
            "**You**"
            if message["role"] == "user"
            else "**DocuMind**"
        )

        lines.append(f"{who}\n\n{message['text']}\n")

        if message.get("sources"):
            lines.append("_Sources:_")

            for source in message["sources"]:
                lines.append(
                    f"- {source.get('source', 'Unknown source')} "
                    f"(page {source.get('page_number', '—')})"
                )

            lines.append("")

    return "\n".join(lines)


# ---------------- Source citations ----------------

def render_sources(chunks):
    with st.expander(
        f"📚 {len(chunks)} retrieved source chunk(s)"
    ):
        for chunk in chunks:
            cited = " · cited" if chunk.get("cited") else ""

            source = chunk.get("source", "Unknown source")
            page = chunk.get("page_number", "—")
            rank = chunk.get("rank", "—")

            st.markdown(
                f"**[{rank}] {source} · page {page}{cited}**"
            )

            st.text(chunk.get("text", ""))


# ---------------- Upload documents ----------------

def render_upload_card():
    with st.container(border=True):
        st.markdown(
            '<div class="card-title">📎 Add documents</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="card-desc">'
            'Upload one or more PDFs, then index them '
            'to make their contents searchable.</div>',
            unsafe_allow_html=True,
        )

        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )

        if st.button(
            "➕ Index PDFs",
            type="primary",
            use_container_width=True,
            disabled=not uploaded_files,
        ):
            payload = [
                (
                    "files",
                    (
                        file.name,
                        file.getvalue(),
                        "application/pdf",
                    ),
                )
                for file in uploaded_files
            ]

            with st.spinner(
                "Reading, chunking, and indexing your PDFs..."
            ):
                result = api(
                    "POST",
                    "/api/documents",
                    files=payload,
                )

            if result is not None:
                for item in result.get("results", []):
                    if (
                        item.get("status") == "failed"
                        or item.get("error")
                    ):
                        st.error(
                            f"{item.get('filename', 'Document')}: "
                            f"{item.get('error') or 'Indexing failed'}"
                        )
                    else:
                        st.success(
                            f"{item.get('filename', 'Document')}: "
                            f"{item.get('status', 'indexed')}"
                        )

                st.rerun()


# ---------------- Load API metadata ----------------

meta = api("GET", "/api/meta")

if meta is None:
    st.error(
        "DocMind could not connect to its backend. "
        "Check API_URL and backend configuration."
    )
    st.stop()


# ---------------- Sidebar ----------------

with st.sidebar:
    st.markdown(
        '<div class="side-brand">DocuMind</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="side-status">'
        '<span class="dot"></span>Connected</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown(
        '<div class="side-label">Documents</div>',
        unsafe_allow_html=True,
    )

    render_upload_card()

    documents = api("GET", "/api/documents") or []

    ready_docs = {
        doc["id"]: doc
        for doc in documents
        if doc.get("status") == "ready"
    }

    selected_ids = st.multiselect(
        "Search in",
        list(ready_docs),
        format_func=lambda doc_id: ready_docs[doc_id]["filename"],
        placeholder="All indexed documents",
    )

    st.markdown(
        '<div class="side-label">Retrieval settings</div>',
        unsafe_allow_html=True,
    )

    retrieval_modes = meta.get(
        "retrieval_modes",
        [meta.get("default_mode", "default")],
    )

    default_mode = meta.get(
        "default_mode",
        retrieval_modes[0],
    )

    mode_index = (
        retrieval_modes.index(default_mode)
        if default_mode in retrieval_modes
        else 0
    )

    retrieval_mode = st.selectbox(
        "Retrieval mode",
        retrieval_modes,
        index=mode_index,
    )

    top_k = st.slider(
        "Passages to retrieve",
        1,
        10,
        int(meta.get("top_k", 5)),
    )

    show_sources = st.toggle(
        "Show retrieved sources",
        value=True,
    )

    if documents:
        with st.expander("Manage documents"):
            for document in documents:
                left, right = st.columns([5, 1])

                left.write(
                    f"{document['filename']} · "
                    f"{document['status']}"
                )

                if right.button(
                    "🗑",
                    key=f"delete_{document['id']}",
                    help=f"Delete {document['filename']}",
                ):
                    if api(
                        "DELETE",
                        f"/api/documents/{document['id']}",
                    ):
                        st.rerun()

    if state.messages:
        st.download_button(
            "⬇️ Export conversation",
            data=export_chat_md(),
            file_name="documind_conversation.md",
            mime="text/markdown",
            use_container_width=True,
        )

    if st.button(
        "🗑️ Clear conversation",
        use_container_width=True,
    ):
        state.messages = []
        st.rerun()


# ---------------- Hero section ----------------

st.markdown(
    """
    <div class="hero">
        <div class="logo">D</div>
        <div class="hero-title">DocuMind</div>
        <div class="hero-sub">
            Chat with your documents — grounded answers
            with cited sources.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not meta.get("llm_configured", False):
    st.warning(
        "GEMINI_API_KEY is not configured. "
        "Add it to your environment or Streamlit secrets "
        "to enable question answering."
    )

if not ready_docs:
    st.info(
        "Add PDF files from the sidebar and select "
        "**Index PDFs** to get started."
    )


# ---------------- Chat history ----------------

for message in state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])

        if (
            message["role"] == "assistant"
            and show_sources
            and message.get("sources")
        ):
            render_sources(message["sources"])


# ---------------- Suggested questions ----------------

if not state.messages and ready_docs:
    st.markdown(
        '<div class="section-label">Try asking</div>',
        unsafe_allow_html=True,
    )

    columns = st.columns(2, gap="small")

    for index, (icon, prompt) in enumerate(SUGGESTIONS):
        if columns[index % 2].button(
            f"{icon}  {prompt}",
            key=f"suggestion_{index}",
            use_container_width=True,
        ):
            state.pending_query = prompt
            st.rerun()


# ---------------- Chat input ----------------

question = st.chat_input(
    "Ask a question about your documents...",
    disabled=(
        not ready_docs
        or not meta.get("llm_configured", False)
    ),
    max_chars=2000,
)

query = question or state.pending_query
state.pending_query = None


# ---------------- Query processing ----------------

if query:
    state.messages.append({
        "role": "user",
        "text": query,
    })

    with st.chat_message("user"):
        st.markdown(query)

    with st.chat_message("assistant"):
        with st.spinner(
            "Retrieving relevant passages "
            "and generating an answer..."
        ):
            result = api(
                "POST",
                "/api/query",
                json={
                    "question": query,
                    "document_ids": selected_ids or None,
                    "mode": retrieval_mode,
                    "top_k": top_k,
                    "session_id": state.session_id,
                },
            )

        if result is not None:
            answer = result.get(
                "answer",
                "I couldn't generate an answer "
                "for this question.",
            )

            retrieved = result.get("retrieved", [])

            st.markdown(answer)

            if show_sources and retrieved:
                render_sources(retrieved)

            state.messages.append({
                "role": "assistant",
                "text": answer,
                "sources": retrieved,
            })

        else:
            state.messages.append({
                "role": "assistant",
                "text": (
                    "I couldn't complete that request. "
                    "Please check the backend error above."
                ),
                "sources": [],
            })

    st.rerun()