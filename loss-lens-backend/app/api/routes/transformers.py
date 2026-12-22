from app.schemas.common import ApiResponse
from app.schemas.responses import Explanation
from app.schemas.transformer import TransformerRead
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/transformers", tags=["transformers"])


@router.get("",response_model=ApiResponse[list[TransformerRead]],response_model_exclude_unset=True)
def list_transformers(run_id: str | None = None, feeder_id: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = ResultStore(settings.data_path).read(run.id, "transformers")
    if feeder_id: rows = [r for r in rows if r["feeder_id"] == feeder_id]
    total = len(rows); start = (page - 1) * page_size
    return {"success": True, "data": rows[start:start + page_size], "meta": {"run_id": run.id, "page": page, "page_size": page_size, "total": total, "total_pages": (total + page_size - 1) // page_size, "is_mock": True}}


@router.get("/{dtr_id}",response_model=ApiResponse[TransformerRead],response_model_exclude_unset=True)
def transformer_detail(dtr_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    row = next((r for r in ResultStore(settings.data_path).read(run.id, "transformers") if r["dtr_id"] == dtr_id), None)
    if not row: raise HTTPException(404, "Transformer not found")
    return {"success": True, "data": row, "meta": {"run_id": run.id, "is_mock": True}}


@router.get("/{dtr_id}/history",response_model=ApiResponse[list[TransformerRead]],response_model_exclude_unset=True)
def transformer_history(dtr_id: str, db: Session = Depends(get_db)):
    rows = []
    from app.models import PipelineRun
    runs = db.query(PipelineRun).filter(PipelineRun.status == "COMPLETED").order_by(PipelineRun.started_at.desc()).all()
    for run in [r for r in runs if r.schema_version!="1.0"][:10]:
        from app.storage.result_store import verify
        verify(run)
        row = next((r for r in ResultStore(settings.data_path).read(run.id, "transformers") if r["dtr_id"] == dtr_id), None)
        if row: rows.append(row)
    return {"success": True, "data": rows, "meta": {"is_mock": settings.integration_mode == "mock"}}


@router.get("/{dtr_id}/explanations",response_model=ApiResponse[Explanation],response_model_exclude_unset=True)
def transformer_explanations(dtr_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    row = next((r for r in ResultStore(settings.data_path).read(run.id, "transformers") if r["dtr_id"] == dtr_id), None)
    if not row: raise HTTPException(404, "Transformer not found")
    return {"success": True, "data": {"dtr_id": dtr_id, "cause_hypotheses": row["cause_hypotheses"], "explanations": row["explanations"]}, "meta": {"run_id": run.id, "is_mock": True}}
