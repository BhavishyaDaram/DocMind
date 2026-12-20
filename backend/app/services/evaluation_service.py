"""Run the retrieval benchmark from the API and persist results in the database."""
import logging
import math
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import BadRequestError, NotFoundError
from app.database.session import get_session_factory
from app.evaluation.dataset import corpus_pdfs, load_dataset, validate_dataset
from app.evaluation.runner import make_configs, run_benchmark
from app.models import EvalRun
from app.schemas.evaluation import DatasetInfo, EvalRunRequest

log = logging.getLogger(__name__)


def _sanitize_json(value):
    """Replace NaN and Infinity floats with None so JSON serialization succeeds across Postgres and SQLite."""
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    if isinstance(value, dict):
        return {key: _sanitize_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_json(item) for item in value]
    return value


def dataset_info(settings: Settings) -> DatasetInfo:
    dataset_dir = Path(settings.eval_dataset_dir)
    try:
        items = load_dataset(dataset_dir)
    except FileNotFoundError as exc:
        raise NotFoundError(f"Benchmark dataset not found at {dataset_dir}. Check EVAL_DATASET_DIR.") from exc

    answerable_count = sum(1 for item in items if item.answerable)
    return DatasetInfo(
        n_questions=len(items),
        n_answerable=answerable_count,
        n_unanswerable=len(items) - answerable_count,
        documents=[pdf.name for pdf in corpus_pdfs(dataset_dir)],
        problems=validate_dataset(items, dataset_dir),
    )


def create_run(db: Session, request: EvalRunRequest, settings: Settings) -> EvalRun:
    info = dataset_info(settings)
    if info.problems:
        raise BadRequestError("The benchmark dataset has validation issues: " + "; ".join(info.problems))

    run = EvalRun(status="running", config=request.model_dump())
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def execute_run(run_id: str, request_data: dict) -> None:
    """Execute a benchmark run in the background using an isolated database session."""
    from app.api.deps import get_pipeline

    settings = get_settings()
    db = get_session_factory()()
    try:
        run = db.get(EvalRun, run_id)
        if run is None:
            return
        request = EvalRunRequest(**request_data)
        try:
            embedder = None
            reranker = None
            llm = None
            if request.include_answers or any(mode != "bm25" for mode in request.modes):
                pipeline = get_pipeline()
                embedder = pipeline.embedder
                reranker = pipeline.retriever.reranker
                llm = pipeline.llm if request.include_answers else None

            configs = [
                config
                for chunk_size in request.chunk_sizes
                for config in make_configs(request.modes, [chunk_size], top_k=request.top_k)
            ]
            result = run_benchmark(settings.eval_dataset_dir, configs, embedder, reranker, llm)
            run.results = _sanitize_json(result)
            run.status = "completed"
        except Exception as exc:
            log.exception("Evaluation run %s failed", run_id)
            run.status = "failed"
            run.error_message = str(exc)[:500]
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
    finally:
        db.close()


def list_runs(db: Session, limit: int = 20) -> list[EvalRun]:
    return list(db.scalars(select(EvalRun).order_by(EvalRun.created_at.desc()).limit(limit)))


def get_run(db: Session, run_id: str) -> EvalRun:
    run = db.get(EvalRun, run_id)
    if run is None:
        raise NotFoundError(f"Evaluation run '{run_id}' was not found.")
    return run
