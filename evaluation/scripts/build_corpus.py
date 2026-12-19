"""Build evaluation/dataset/docs/rag_field_notes.pdf and evaluation/dataset/qa_set.jsonl.

Run:  python evaluation/scripts/build_corpus.py
Requires: reportlab. The script verifies that every expected passage really sits on the
claimed page of the generated PDF, so the dataset cannot silently drift from the corpus.
"""
import json
import re
import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

sys.path.insert(0, str(Path(__file__).parent))
import corpus  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "dataset" / "docs" / corpus.SOURCE
QA_PATH = ROOT / "dataset" / "qa_set.jsonl"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def build_pdf() -> None:
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=styles["BodyText"], fontSize=11.5, leading=17, spaceAfter=10)
    head = ParagraphStyle("h", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    doc = SimpleDocTemplate(str(PDF_PATH), pagesize=A4, title=corpus.TITLE, author="DocMind benchmark",
                            leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2.2 * cm, bottomMargin=2.2 * cm)
    story = []
    for i, (heading, paragraphs) in enumerate(corpus.PAGES):
        if i == 0:
            story += [Paragraph(corpus.TITLE, styles["Title"]), Spacer(1, 6)]
        story.append(Paragraph(heading, head))
        story += [Paragraph(p, body) for p in paragraphs]
        if i < len(corpus.PAGES) - 1:
            story.append(PageBreak())
    doc.build(story)


def verify_and_write_dataset() -> None:
    from pypdf import PdfReader

    pages = [norm(p.extract_text() or "") for p in PdfReader(str(PDF_PATH)).pages]
    if len(pages) != len(corpus.PAGES):
        sys.exit(f"PDF has {len(pages)} pages, expected {len(corpus.PAGES)}; shrink a page.")
    rows = []
    for qid, qtype, question, ref, page, passage in corpus.ANSWERABLE:
        if norm(passage) not in pages[page - 1]:
            sys.exit(f"{qid}: passage not found on page {page}: {passage!r}")
        rows.append({"id": qid, "type": qtype, "question": question, "reference_answer": ref,
                     "source": corpus.SOURCE, "pages": [page], "expected_passage": passage})
    for qid, question in corpus.UNANSWERABLE:
        rows.append({"id": qid, "type": "unanswerable", "question": question,
                     "reference_answer": corpus.NO_ANSWER, "source": None, "pages": [], "expected_passage": None})
    QA_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"wrote {PDF_PATH.name} ({len(pages)} pages) and {len(rows)} questions "
          f"({len(corpus.ANSWERABLE)} answerable, {len(corpus.UNANSWERABLE)} unanswerable)")


if __name__ == "__main__":
    build_pdf()
    verify_and_write_dataset()
