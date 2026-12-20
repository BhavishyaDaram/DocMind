from fastapi import APIRouter, BackgroundTasks, Depends, Query

from app.api.deps import get_db, get_settings
from app.core.config import Settings
from app.schemas.evaluation import DatasetInfo, EvalRunOut, EvalRunRequest
from app.services import evaluation_service

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("/dataset", response_model=DatasetInfo)
def dataset(settings: Settings = Depends(get_settings)):
    return evaluation_service.dataset_info(settings)


@router.post("/runs", response_model=EvalRunOut, status_code=202)
def start_run(req: EvalRunRequest, background: BackgroundTasks, db=Depends(get_db), settings: Settings = Depends(get_settings)):
    """Start a benchmark in the background. Poll GET /api/evaluation/runs/{id} for the result."""
    run = evaluation_service.create_run(db, req, settings)
    background.add_task(evaluation_service.execute_run, run.id, req.model_dump())
    return run


@router.get("/runs", response_model=list[EvalRunOut])
def runs(limit: int = Query(20, ge=1, le=100), db=Depends(get_db)):
    return evaluation_service.list_runs(db, limit)


@router.get("/runs/{run_id}", response_model=EvalRunOut)
def run_detail(run_id: str, db=Depends(get_db)):
    return evaluation_service.get_run(db, run_id)
