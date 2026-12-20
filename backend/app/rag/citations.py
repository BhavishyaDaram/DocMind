"""Parse [n] citation markers in an answer and map them to retrieved passages."""
import re
from dataclasses import dataclass

from app.rag.types import RetrievedChunk

NO_ANSWER = "I could not find the answer in the document."
_MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


@dataclass
class Citation:
    n: int
    document_id: str
    source: str
    page_number: int
    chunk_id: str


def is_refusal(answer: str) -> bool:
    return NO_ANSWER.lower().rstrip(".") in answer.lower()


def extract_numbers(answer: str, n_sources: int) -> list[int]:
    found: set[int] = set()
    for match in _MARKER.finditer(answer):
        for part in match.group(1).split(","):
            number = int(part)
            if 1 <= number <= n_sources:  # drop numbers that match no retrieved passage
                found.add(number)
    return sorted(found)


def build_citations(answer: str, retrieved: list[RetrievedChunk]) -> list[Citation]:
    if is_refusal(answer):
        return []
    citations: list[Citation] = []
    for index in extract_numbers(answer, len(retrieved)):
        chunk = retrieved[index - 1].chunk
        citations.append(
            Citation(
                n=index,
                document_id=chunk.doc_id,
                source=chunk.source,
                page_number=chunk.page_number,
                chunk_id=chunk.id,
            )
        )
    return citations
