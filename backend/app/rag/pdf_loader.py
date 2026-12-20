"""PDF text extraction with page numbers."""
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError


class PdfLoadError(Exception):
    """The file could not be read as a text PDF."""


def load_pdf_pages(path: str | Path) -> list[tuple[int, str]]:
    """Return [(page_number, text)] for pages that contain text. Page numbers are 1-based."""
    try:
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise PdfLoadError("The PDF is password protected.")
        pages = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append((index, text))
    except PdfLoadError:
        raise
    except (PyPdfError, OSError, ValueError, KeyError) as exc:
        raise PdfLoadError(f"The file is not a readable PDF: {exc}") from exc
    if not pages:
        raise PdfLoadError(
            "No extractable text was found in this PDF. Scanned or image-only PDFs require OCR, which isn't supported yet."
        )
    return pages


def count_pages(path: str | Path) -> int:
    return len(PdfReader(str(path)).pages)
