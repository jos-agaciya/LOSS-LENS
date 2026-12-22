from app.schemas.common import ApiResponse
from app.schemas.responses import Baselines
from app.schemas.responses import Coverage
from app.schemas.evaluation import EvaluationRead
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("",response_model=ApiResponse[EvaluationRead],response_model_exclude_unset=True)
def evaluation(run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    data = ResultStore(settings.data_path).read(run.id, "evaluation")
    return {"success": True, "data": data, "meta": {"run_id": run.id, "is_mock": True}}


@router.get("/baselines",response_model=ApiResponse[Baselines],response_model_exclude_unset=True)
def baselines(run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    data = ResultStore(settings.data_path).read(run.id, "evaluation")
    return {"success": True, "data": {"feeder_balance_baseline": data["feeder_balance_baseline"], "proportional_allocation_baseline": data["proportional_allocation_baseline"], "random_inspection_baseline": data["random_inspection_baseline"]}, "meta": {"run_id": run.id, "is_mock": True}}


@router.get("/coverage",response_model=ApiResponse[Coverage],response_model_exclude_unset=True)
def coverage(run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    data = ResultStore(settings.data_path).read(run.id, "evaluation")
    return {"success": True, "data": {"empirical_90_interval_coverage": data["empirical_90_interval_coverage"], "error_vs_metering_coverage": data["error_vs_metering_coverage"], "ground_truth_available": data["ground_truth_available"]}, "meta": {"run_id": run.id, "is_mock": True}}
