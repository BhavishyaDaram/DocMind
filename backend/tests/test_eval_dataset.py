from app.evaluation.dataset import corpus_pdfs, load_dataset, validate_dataset
from tests._paths import DATASET_DIR


def test_benchmark_dataset_is_valid_and_sized():
    items = load_dataset(DATASET_DIR)
    assert 20 <= len(items) <= 30
    assert validate_dataset(items, DATASET_DIR) == []
    assert any(not i.answerable for i in items)
    assert len(corpus_pdfs(DATASET_DIR)) >= 1


def test_validation_catches_wrong_page_and_missing_fields():
    items = load_dataset(DATASET_DIR)
    items[0].pages = [6]
    items[1].expected_passage = None
    problems = validate_dataset(items, DATASET_DIR)
    assert any(items[0].id in p for p in problems) and any(items[1].id in p for p in problems)
