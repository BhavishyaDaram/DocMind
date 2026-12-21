import pytest

from app.rag.chunking import chunk_pages
from app.rag.embeddings import FakeEmbedder
from app.rag.reranker import OverlapReranker
from app.rag.retriever import MODES, RetrievalError, Retriever
from app.rag.vector_store import InMemoryVectorStore

PAGES_A = [(1, "The capital of France is Paris. Paris has the Eiffel Tower."),
           (2, "Gradient descent minimises a loss function step by step.")]
PAGES_B = [(1, "Error code E1042 means the disk is full and writes will fail.")]


def make_retriever(reranker=True, embedder=True):
    store, emb = InMemoryVectorStore(), FakeEmbedder()
    for doc_id, pages in (("A", PAGES_A), ("B", PAGES_B)):
        chunks = chunk_pages(pages, doc_id, f"{doc_id}.pdf", 500, 50)
        store.add(chunks, emb.embed_documents([c.text for c in chunks]))
    return Retriever(store, emb if embedder else None, OverlapReranker() if reranker else None)


def test_every_mode_finds_the_right_chunk():
    r = make_retriever()
    for mode in MODES:
        top = r.retrieve("what does error E1042 mean", mode, 2)
        assert top and top[0].chunk.doc_id == "B", mode


def test_document_filter_is_respected():
    r = make_retriever()
    for mode in MODES:
        hits = r.retrieve("gradient descent loss", mode, 4, doc_ids=["A"])
        assert hits and {h.chunk.doc_id for h in hits} == {"A"}, mode


def test_empty_filter_returns_nothing():
    assert make_retriever().retrieve("anything", "hybrid", 3, doc_ids=[]) == []


def test_unknown_mode_and_missing_components():
    with pytest.raises(RetrievalError):
        make_retriever().retrieve("x", "magic", 3)
    with pytest.raises(RetrievalError):
        make_retriever(reranker=False).retrieve("x", "hybrid_rerank", 3)
    with pytest.raises(RetrievalError):
        make_retriever(embedder=False).retrieve("x", "vector", 3)
    assert make_retriever(embedder=False).retrieve("error E1042", "bm25", 1)


def test_bm25_cache_invalidation_after_delete():
    r = make_retriever()
    assert r.retrieve("E1042", "bm25", 1)
    r.store.delete_document("B")
    r.invalidate()
    assert r.retrieve("E1042", "bm25", 1) == []
