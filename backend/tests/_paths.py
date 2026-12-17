from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = REPO_ROOT / "evaluation" / "dataset"
CORPUS_PDF = DATASET_DIR / "docs" / "rag_field_notes.pdf"
