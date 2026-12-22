from app.schemas.common import ApiResponse
from app.schemas.responses import Accepted
from app.schemas.responses import Manifest
from app.schemas.pipeline import PipelineRunRead
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db,get_current_user
from app.config import settings
from app.schemas.pipeline import PipelineRunRequest
from app.pipeline.orchestrator import PipelineOrchestrator
from app.models import PipelineRun

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/run", status_code=202,response_model=ApiResponse[Accepted],response_model_exclude_unset=True)
def start_pipeline(request: PipelineRunRequest,user=Depends(get_current_user), db: Session = Depends(get_db)):
    if db.query(PipelineRun).filter(PipelineRun.status.in_(["RUNNING","PENDING"])).first():
        raise HTTPException(409, "A pipeline run is already in progress")
    end = request.analysis_end or datetime.now(timezone.utc)
    start=request.analysis_start or end-timedelta(days=30)
    if start>=end or end>datetime.now(timezone.utc) or request.dataset_version!="demo-1.0":
        raise HTTPException(422,"Invalid analysis period or dataset version")
    if request.dataset_mode=="real" or settings.dataset_mode!="simulated":
        raise HTTPException(503,"Real data adapter unavailable")
    if request.dataset_mode not in ("real", "simulated"):
        raise HTTPException(422, "dataset_mode must be real or simulated")
    if request.integration_mode != "mock" or settings.integration_mode!="mock":
        raise HTTPException(503, "INTEGRATION_MODE=integrated is unavailable: missing external adapters")
    run_id = PipelineOrchestrator().start(request.dataset_mode, request.integration_mode, start, end, request.seed, user.id)
    return {"success": True, "data": {"run_id": run_id, "status": "PENDING"}, "meta": {"run_id": run_id, "dataset_mode": request.dataset_mode, "integration_mode": request.integration_mode, "is_mock": True}}


@router.get("/runs",response_model=ApiResponse[list[PipelineRunRead]],response_model_exclude_unset=True)
def list_runs(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    runs = db.query(PipelineRun).order_by(PipelineRun.started_at.desc()).all()
    total = len(runs); start = (page - 1) * page_size
    data = [{"run_id": r.id, "dataset_mode": r.dataset_mode, "integration_mode": r.integration_mode, "dataset_version": r.dataset_version, "dataset_hash": r.dataset_hash, "schema_version": r.schema_version, "module_versions": r.module_versions, "analysis_start": r.analysis_start, "analysis_end": r.analysis_end, "status": r.status, "current_stage": r.current_stage, "progress_pct": r.progress_pct, "started_at": r.started_at, "completed_at": r.completed_at, "error_message": r.error_message, "output_manifest": r.output_manifest, "created_by": r.created_by} for r in runs[start:start + page_size]]
    return {"success": True, "data": data, "meta": {"page": page, "page_size": page_size, "total": total, "total_pages": (total + page_size - 1) // page_size, "is_mock": True}}


@router.get("/runs/{run_id}",response_model=ApiResponse[PipelineRunRead],response_model_exclude_unset=True)
def run_detail(run_id: str, db: Session = Depends(get_db)):
    run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
    if not run: raise HTTPException(404, "Pipeline run not found")
    return {"success": True, "data": {"run_id": run.id, "dataset_mode": run.dataset_mode, "integration_mode": run.integration_mode, "dataset_version": run.dataset_version, "dataset_hash": run.dataset_hash, "schema_version": run.schema_version, "module_versions": run.module_versions, "analysis_start": run.analysis_start, "analysis_end": run.analysis_end, "status": run.status, "current_stage": run.current_stage, "progress_pct": run.progress_pct, "started_at": run.started_at, "completed_at": run.completed_at, "error_message": run.error_message, "output_manifest": run.output_manifest, "created_by": run.created_by}, "meta": {"run_id": run_id, "is_mock": run.integration_mode == "mock"}}


@router.get("/runs/{run_id}/manifest",response_model=ApiResponse[Manifest],response_model_exclude_unset=True)
def run_manifest(run_id: str, db: Session = Depends(get_db)):
    run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
    if not run: raise HTTPException(404, "Pipeline run not found")
    if run.status != "COMPLETED": raise HTTPException(409, "Pipeline run has not published a manifest")
    from app.storage.result_store import verify
    verify(run)
    return {"success": True, "data": run.output_manifest, "meta": {"run_id": run_id, "is_mock": run.integration_mode == "mock"}}
