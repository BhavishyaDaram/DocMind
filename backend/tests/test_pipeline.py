import pytest

from app.rag.citations import NO_ANSWER
from app.rag.embeddings import FakeEmbedder
from app.rag.generator import FakeLLM, LLMError, build_context
from app.rag.pdf_loader import PdfLoadError
from app.rag.pipeline import RAGPipeline
from app.rag.reranker import OverlapReranker
from app.rag.retriever import Retriever
from app.rag.vector_store import InMemoryVectorStore
from tests._paths import CORPUS_PDF


def make_pipeline(llm=None):
    emb = FakeEmbedder()
    retriever = Retriever(InMemoryVectorStore(), emb, OverlapReranker())
    return RAGPipeline(retriever, emb, llm or (lambda: FakeLLM()), 800, 120, "hybrid_rerank", 4)


def test_ingest_answer_with_page_citation():
    p = make_pipeline()
    stats = p.ingest_pdf(CORPUS_PDF, "doc1", "rag_field_notes.pdf")
    assert stats.pages == 6 and stats.chunks >= 6
    result = p.answer("What constant is usually used in reciprocal rank fusion?")
    assert result.retrieved and result.citations
    assert result.citations[0].source == "rag_field_notes.pdf"
    assert result.citations[0].page_number == result.retrieved[0].chunk.page_number == 3
    assert result.latency_ms >= 0


def test_no_documents_gives_refusal_without_calling_llm():
    def boom():
        raise AssertionError("LLM must not be called when nothing was retrieved")

    result = make_pipeline(boom).answer("anything at all")
    assert result.answer == NO_ANSWER and result.citations == [] and result.retrieved == []


def test_delete_document_removes_it_from_retrieval():
    p = make_pipeline()
    p.ingest_pdf(CORPUS_PDF, "doc1", "rag_field_notes.pdf")
    p.delete_document("doc1")
    assert p.retrieve("reciprocal rank fusion", mode="bm25") == []


def test_unreadable_pdf_raises_clean_error(tmp_path=None):
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        bad = os.path.join(d, "bad.pdf")
        open(bad, "wb").write(b"not a pdf at all")
        with pytest.raises(PdfLoadError):
            make_pipeline().ingest_pdf(bad, "x", "bad.pdf")


def test_context_is_numbered_with_file_and_page():
    p = make_pipeline()
    p.ingest_pdf(CORPUS_PDF, "doc1", "rag_field_notes.pdf")
    ctx = build_context(p.retrieve("retrieved passages question", mode="bm25", top_k=2))
    assert ctx.startswith("[1] (rag_field_notes.pdf, p.") and "\n\n[2] (rag_field_notes.pdf, p." in ctx


def test_llm_error_type_exists():
    assert issubclass(LLMError, Exception)
