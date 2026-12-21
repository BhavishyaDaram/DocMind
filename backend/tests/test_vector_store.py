import tempfile

import pytest

from app.rag.embeddings import FakeEmbedder
from app.rag.types import Chunk
from app.rag.vector_store import InMemoryVectorStore

EMB = FakeEmbedder()
CHUNKS = [
    Chunk("a-0", "gradient descent minimises loss", "A", "a.pdf", 1, 0),
    Chunk("a-1", "cosine similarity compares vector angles", "A", "a.pdf", 2, 1),
    Chunk("b-0", "tractors are farm vehicles", "B", "b.pdf", 1, 0),
]


def _filled(store):
    store.add(CHUNKS, EMB.embed_documents([c.text for c in CHUNKS]))
    return store


def _contract(store):
    top = store.query(EMB.embed_query("gradient descent loss"), 2)
    assert top[0].chunk.id == "a-0" and top[0].score >= top[1].score
    only_b = store.query(EMB.embed_query("gradient descent loss"), 3, ["B"])
    assert [r.chunk.id for r in only_b] == ["b-0"]
    assert store.query(EMB.embed_query("anything"), 3, []) == []
    assert store.count() == 3 and store.count("A") == 2
    assert {c.id for c in store.get_all(["A"])} == {"a-0", "a-1"}
    assert top[0].chunk.page_number == 1 and top[0].chunk.source == "a.pdf"
    store.delete_document("A")
    assert store.count() == 1 and store.count("A") == 0


def test_in_memory_store_contract():
    _contract(_filled(InMemoryVectorStore()))


def test_chroma_store_contract_when_chromadb_is_installed():
    pytest.importorskip("chromadb")
    from app.rag.vector_store import ChromaVectorStore

    with tempfile.TemporaryDirectory() as d:
        _contract(_filled(ChromaVectorStore(d, collection="contract_test")))


def test_chroma_store_survives_reopen_when_chromadb_is_installed():
    pytest.importorskip("chromadb")
    from app.rag.vector_store import ChromaVectorStore

    with tempfile.TemporaryDirectory() as d:
        _filled(ChromaVectorStore(d, collection="persist_test"))
        assert ChromaVectorStore(d, collection="persist_test").count() == 3
