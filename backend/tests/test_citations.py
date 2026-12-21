from app.rag.citations import NO_ANSWER, build_citations, extract_numbers, is_refusal
from app.rag.types import Chunk, RetrievedChunk


def docs(n):
    return [RetrievedChunk(Chunk(f"c{i}", "t", f"d{i}", f"f{i}.pdf", i + 10, i), 1.0) for i in range(1, n + 1)]


def test_extract_simple_and_grouped_markers():
    assert extract_numbers("A [1][3]", 4) == [1, 3]
    assert extract_numbers("A [2, 3] and [2]", 4) == [2, 3]


def test_out_of_range_numbers_are_dropped():
    assert extract_numbers("A [9] B [0]", 4) == []


def test_no_markers():
    assert extract_numbers("plain answer", 4) == []


def test_build_citations_maps_to_file_and_page():
    cites = build_citations("Fact [2].", docs(3))
    assert len(cites) == 1
    assert (cites[0].n, cites[0].source, cites[0].page_number, cites[0].document_id) == (2, "f2.pdf", 12, "d2")


def test_refusal_has_no_citations_even_with_markers():
    assert is_refusal(NO_ANSWER)
    assert is_refusal("Sorry. I could not find the answer in the document")
    assert build_citations(NO_ANSWER + " [1]", docs(2)) == []
    assert not is_refusal("The answer is 42 [1]")
