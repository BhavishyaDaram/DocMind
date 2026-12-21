from app.models import Document
from app.rag.vector_store import InMemoryVectorStore
from app.services.document_service import reconcile_documents
from tests.conftest import upload


def test_documents_with_missing_vectors_are_marked_failed(client, corpus_pdf_bytes):
    from app.database.session import get_session_factory

    doc_id = upload(client, "notes.pdf", corpus_pdf_bytes).json()["results"][0]["document"]["id"]
    with get_session_factory()() as db:
        # Simulate a restart on an ephemeral disk: the database row survives, the vectors do not.
        assert reconcile_documents(db, InMemoryVectorStore()) == 1
        doc = db.get(Document, doc_id)
        assert doc.status == "failed" and "upload the PDF again" in doc.error_message
    assert client.get(f"/api/documents/{doc_id}").json()["status"] == "failed"


def test_healthy_documents_are_left_alone(client, corpus_pdf_bytes):
    from app.api.deps import get_vector_store
    from app.database.session import get_session_factory

    upload(client, "notes.pdf", corpus_pdf_bytes)
    with get_session_factory()() as db:
        assert reconcile_documents(db, get_vector_store()) == 0
