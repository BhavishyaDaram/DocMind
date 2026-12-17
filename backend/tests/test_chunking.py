import pytest

from app.rag.chunking import chunk_pages, split_text

TEXT = ("Alpha beta gamma delta. " * 40 + "\n\n" + "Epsilon zeta eta theta. " * 40).strip()


def test_chunks_respect_size_limit():
    for chunk in split_text(TEXT, 200, 40):
        assert 0 < len(chunk) <= 200


def test_no_content_is_lost():
    words = set(TEXT.split())
    seen = set()
    for chunk in split_text(TEXT, 200, 40):
        seen.update(chunk.split())
    assert words <= seen


def test_consecutive_chunks_overlap():
    chunks = split_text(TEXT, 200, 60)
    assert len(chunks) > 2
    shared = [set(a.split()) & set(b.split()) for a, b in zip(chunks, chunks[1:])]
    assert all(shared)


def test_zero_overlap_and_short_text():
    assert split_text("short text", 100, 0) == ["short text"]


def test_empty_text_gives_no_chunks():
    assert split_text("   \n  ", 100, 10) == []


def test_invalid_parameters():
    with pytest.raises(ValueError):
        split_text("x", 0, 0)
    with pytest.raises(ValueError):
        split_text("x", 10, 10)


def test_unbroken_text_is_hard_split():
    chunks = split_text("x" * 450, 100, 0)
    assert all(len(c) <= 100 for c in chunks) and "".join(chunks) == "x" * 450


def test_chunk_pages_keeps_page_numbers_and_ids():
    chunks = chunk_pages([(1, "One. " * 100), (3, "Three. " * 100)], "doc", "f.pdf", 120, 20)
    assert {c.page_number for c in chunks} == {1, 3}
    assert [c.id for c in chunks] == [f"doc-{i}" for i in range(len(chunks))]
    assert all(c.source == "f.pdf" and c.doc_id == "doc" for c in chunks)
