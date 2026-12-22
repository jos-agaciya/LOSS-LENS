from app.schemas.common import ApiResponse
from app.schemas.meter_next import MeterNextRead
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/meter-next", tags=["meter-next"])


@router.get("",response_model=ApiResponse[list[MeterNextRead]],response_model_exclude_unset=True)
def meter_next(feeder_id: str | None = None, run_id: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = ResultStore(settings.data_path).read(run.id, "meter_next")
    if feeder_id: rows = [r for r in rows if r["feeder_id"] == feeder_id]
    total = len(rows); start = (page - 1) * page_size
    return {"success": True, "data": rows[start:start + page_size], "meta": {"run_id": run.id, "page": page, "page_size": page_size, "total": total, "total_pages": (total + page_size - 1) // page_size, "is_mock": True}}
