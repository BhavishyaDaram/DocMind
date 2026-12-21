"""Shared fixtures. API tests run fully offline: fake embedder, fake LLM, in-memory vectors, SQLite."""
import io

import pytest
from fastapi.testclient import TestClient

from tests._paths import CORPUS_PDF, DATASET_DIR


def _clear_caches():
    from app.api.deps import get_pipeline, get_vector_store
    from app.core.config import get_settings
    from app.database.session import get_engine, get_session_factory

    for fn in (get_pipeline, get_vector_store, get_session_factory, get_engine, get_settings):
        fn.cache_clear()


@pytest.fixture
def make_client(tmp_path, monkeypatch):
    """Factory so a test can override settings: make_client(LLM_BACKEND="gemini")."""
    created = []

    def factory(**overrides):
        env = {
            "DATABASE_URL": f"sqlite:///{tmp_path}/test.db",
            "CHROMA_DIR": str(tmp_path / "chroma"),
            "UPLOAD_DIR": str(tmp_path / "uploads"),
            "AUTO_CREATE_TABLES": "true",
            "EMBEDDING_BACKEND": "fake",
            "LLM_BACKEND": "fake",
            "RERANKER_BACKEND": "overlap",
            "VECTOR_BACKEND": "memory",
            "MAX_UPLOAD_MB": "1",
            "MAX_FILES_PER_REQUEST": "3",
            "CORS_ORIGINS": "http://localhost:5173",
            "EVAL_DATASET_DIR": str(DATASET_DIR),
            "GEMINI_API_KEY": "",
        }
        env.update({k.upper(): str(v) for k, v in overrides.items()})
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        _clear_caches()
        from app.main import create_app

        client = TestClient(create_app(), raise_server_exceptions=False)
        client.__enter__()
        created.append(client)
        return client

    yield factory
    for client in created:
        client.__exit__(None, None, None)
    _clear_caches()


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture
def corpus_pdf_bytes() -> bytes:
    return CORPUS_PDF.read_bytes()


def make_pdf(text: str) -> bytes:
    """Tiny one-page PDF containing `text` (needs reportlab, a dev dependency)."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 780
    for line in text.split("\n"):
        c.drawString(60, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


def upload(client, name: str, content: bytes, content_type: str = "application/pdf"):
    return client.post("/api/documents", files=[("files", (name, content, content_type))])
