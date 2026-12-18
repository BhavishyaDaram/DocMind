import os
import tempfile

import pytest

from app.rag.pdf_loader import PdfLoadError, count_pages, load_pdf_pages
from tests._paths import CORPUS_PDF


def test_pages_are_numbered_from_one_and_contain_text():
    pages = load_pdf_pages(CORPUS_PDF)
    assert [n for n, _ in pages] == [1, 2, 3, 4, 5, 6]
    assert "Retrieval-augmented generation" in pages[0][1]
    assert count_pages(CORPUS_PDF) == 6


def test_non_pdf_content_raises_clean_error():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.pdf")
        with open(path, "wb") as fh:
            fh.write(b"plain text, not a pdf")
        with pytest.raises(PdfLoadError):
            load_pdf_pages(path)


def test_missing_file_raises_clean_error():
    with pytest.raises(PdfLoadError):
        load_pdf_pages("/definitely/not/here.pdf")
