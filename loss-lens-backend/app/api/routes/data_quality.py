from app.schemas.common import ApiResponse
from app.schemas.data_quality import DataQualityRead
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/data-quality", tags=["data-quality"])


@router.get("",response_model=ApiResponse[list[DataQualityRead]],response_model_exclude_unset=True)
def data_quality(run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = ResultStore(settings.data_path).read(run.id, "data_quality")
    return {"success": True, "data": rows, "meta": {"run_id": run.id, "is_mock": True}}


@router.get("/{feeder_id}",response_model=ApiResponse[DataQualityRead],response_model_exclude_unset=True)
def feeder_quality(feeder_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    row = next((r for r in ResultStore(settings.data_path).read(run.id, "data_quality") if r["feeder_id"] == feeder_id), None)
    if not row: raise HTTPException(404, "Data-quality record not found")
    return {"success": True, "data": row, "meta": {"run_id": run.id, "is_mock": True}}
