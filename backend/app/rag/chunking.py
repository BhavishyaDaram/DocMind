"""Page-aware text chunking with overlap (pure Python, no dependencies).

Chunks never span two pages, so every chunk has one exact page number and
citations are precise. Trade-off: a sentence that crosses a page break is split.
"""
from app.rag.types import Chunk

_SEPARATORS = ["\n\n", "\n", ". ", " "]


def _split_units(text: str, size: int, seps: list[str]) -> list[str]:
    """Break text into pieces no longer than `size`, preferring natural boundaries."""
    if len(text) <= size:
        return [text]
    if not seps:
        return [text[i : i + size] for i in range(0, len(text), size)]
    sep, rest = seps[0], seps[1:]
    parts = text.split(sep)
    if len(parts) == 1:
        return _split_units(text, size, rest)
    units: list[str] = []
    for i, part in enumerate(parts):
        piece = part + (sep if i < len(parts) - 1 else "")
        if not piece:
            continue
        if len(piece) > size:
            units.extend(_split_units(piece, size, rest))
        else:
            units.append(piece)
    return units


def _overlap_tail(text: str, n: int) -> str:
    """Last ~n characters of text, starting at a word boundary."""
    if n <= 0:
        return ""
    tail = text[-n:]
    space = tail.find(" ")
    if 0 <= space < len(tail) - 1:
        tail = tail[space + 1 :]
    return tail


def split_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size")
    text = text.strip()
    if not text:
        return []
    chunks: list[str] = []
    current = ""
    for unit in _split_units(text, chunk_size, _SEPARATORS):
        if current and len(current) + len(unit) > chunk_size:
            chunks.append(current.strip())
            candidate = _overlap_tail(current, chunk_overlap) + unit
            current = candidate if len(candidate) <= chunk_size else unit
        else:
            current += unit
    if current.strip():
        chunks.append(current.strip())
    return [c for c in chunks if c]


def chunk_pages(
    pages: list[tuple[int, str]],
    doc_id: str,
    source: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page_number, text in pages:
        for piece in split_text(text, chunk_size, chunk_overlap):
            index = len(chunks)
            chunks.append(
                Chunk(
                    id=f"{doc_id}-{index}",
                    text=piece,
                    doc_id=doc_id,
                    source=source,
                    page_number=page_number,
                    chunk_index=index,
                )
            )
    return chunks
