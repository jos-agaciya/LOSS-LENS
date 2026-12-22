from app.schemas.common import ApiResponse
from app.schemas.feeder import FeederRead
from app.schemas.transformer import TransformerRead
from app.schemas.responses import Trend
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/feeders", tags=["feeders"])


def resolve_run(db: Session, run_id: str | None):
    from app.models import PipelineRun
    if run_id:
        run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
    else:
        run = db.query(PipelineRun).filter(PipelineRun.status == "COMPLETED").order_by(PipelineRun.started_at.desc()).first()
    if not run:
        raise HTTPException(404, "No completed pipeline run available")
    if run.status!="COMPLETED": raise HTTPException(409,"Run not completed")
    from app.storage.result_store import verify
    verify(run)
    return run


@router.get("",response_model=ApiResponse[list[FeederRead]],response_model_exclude_unset=True)
def list_feeders(run_id: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), sort: str = "rank", db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = ResultStore(settings.data_path).read(run.id, "feeders")
    if sort not in {"rank","feeder_id","atc_loss_pct","input_energy_kwh","unresolved_energy_kwh","ranking_score"}: raise HTTPException(422,"Invalid sort")
    rows = sorted(rows, key=lambda r: r.get(sort, r["rank"]))
    total = len(rows); start = (page - 1) * page_size
    return {"success": True, "data": rows[start:start + page_size], "meta": {"run_id": run.id, "page": page, "page_size": page_size, "total": total, "total_pages": (total + page_size - 1) // page_size, "is_mock": settings.integration_mode == "mock", "dataset_mode": run.dataset_mode}}


@router.get("/{feeder_id}",response_model=ApiResponse[FeederRead],response_model_exclude_unset=True)
def feeder_detail(feeder_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    row = next((r for r in ResultStore(settings.data_path).read(run.id, "feeders") if r["feeder_id"] == feeder_id), None)
    if not row: raise HTTPException(404, "Feeder not found")
    return {"success": True, "data": row, "meta": {"run_id": run.id, "is_mock": settings.integration_mode == "mock"}}


@router.get("/{feeder_id}/transformers",response_model=ApiResponse[list[TransformerRead]],response_model_exclude_unset=True)
def feeder_transformers(feeder_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = [r for r in ResultStore(settings.data_path).read(run.id, "transformers") if r["feeder_id"] == feeder_id]
    return {"success": True, "data": rows, "meta": {"run_id": run.id, "is_mock": settings.integration_mode == "mock"}}


@router.get("/{feeder_id}/trend",response_model=ApiResponse[list[Trend]],response_model_exclude_unset=True)
def feeder_trend(feeder_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    row = next((r for r in ResultStore(settings.data_path).read(run.id, "feeders") if r["feeder_id"] == feeder_id), None)
    if not row: raise HTTPException(404, "Feeder not found")
    return {"success": True, "data": [{"analysis_start": row["analysis_start"], "analysis_end": row["analysis_end"], "atc_loss_pct": row["atc_loss_pct"], "trend": row["trend"], "run_id": run.id}], "meta": {"run_id": run.id, "is_mock": settings.integration_mode == "mock"}}
