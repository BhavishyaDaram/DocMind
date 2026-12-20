import json
from dataclasses import dataclass, field
from pathlib import Path

from app.rag.pdf_loader import PdfLoadError, load_pdf_pages
from app.rag.text_utils import normalize_whitespace

MIN_QUESTIONS, MAX_QUESTIONS = 20, 30


@dataclass
class QAItem:
    id: str
    type: str  # factual | explain | unanswerable
    question: str
    reference_answer: str
    source: str | None = None
    pages: list[int] = field(default_factory=list)
    expected_passage: str | None = None

    @property
    def answerable(self) -> bool:
        return self.type != "unanswerable"


def load_dataset(dataset_dir: str | Path) -> list[QAItem]:
    path = Path(dataset_dir) / "qa_set.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            items.append(QAItem(**json.loads(line)))
    return items


def corpus_pdfs(dataset_dir: str | Path) -> list[Path]:
    return sorted((Path(dataset_dir) / "docs").glob("*.pdf"))


def validate_dataset(items: list[QAItem], dataset_dir: str | Path) -> list[str]:
    """Return a list of problems (empty list means valid)."""
    problems: list[str] = []
    if not MIN_QUESTIONS <= len(items) <= MAX_QUESTIONS:
        problems.append(f"Expected {MIN_QUESTIONS}-{MAX_QUESTIONS} questions, found {len(items)}.")
    ids = [i.id for i in items]
    if len(ids) != len(set(ids)):
        problems.append("Question ids are not unique.")
    page_text: dict[tuple[str, int], str] = {}
    for pdf in corpus_pdfs(dataset_dir):
        try:
            for number, text in load_pdf_pages(pdf):
                page_text[(pdf.name, number)] = normalize_whitespace(text)
        except PdfLoadError as exc:
            problems.append(f"{pdf.name}: {exc}")
    for item in items:
        if item.answerable:
            if not (item.source and item.pages and item.expected_passage):
                problems.append(f"{item.id}: answerable questions need source, pages and expected_passage.")
                continue
            passage = normalize_whitespace(item.expected_passage)
            if not any(passage in page_text.get((item.source, p), "") for p in item.pages):
                problems.append(f"{item.id}: expected passage not found on page(s) {item.pages} of {item.source}.")
        elif item.source or item.pages or item.expected_passage:
            problems.append(f"{item.id}: unanswerable questions must not have source, pages or passage.")
    if not any(not i.answerable for i in items):
        problems.append("The benchmark has no unanswerable questions (needed for refusal accuracy).")
    return problems
