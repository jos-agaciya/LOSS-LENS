from app.schemas.common import ApiResponse
from app.schemas.inspection import InspectionRead
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/inspections", tags=["inspections"])


@router.get("",response_model=ApiResponse[list[InspectionRead]],response_model_exclude_unset=True)
def inspections(run_id: str | None = None, feeder_id: str | None = None, minimum_expected_value: float | None = None, minimum_confidence: float | None = None, include_abstained: bool = True, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    run = resolve_run(db, run_id)
    rows = ResultStore(settings.data_path).read(run.id, "inspections")
    if feeder_id: rows = [r for r in rows if r["feeder_id"] == feeder_id]
    if minimum_expected_value is not None: rows = [r for r in rows if r["expected_net_value_inr"] >= minimum_expected_value]
    if minimum_confidence is not None: rows = [r for r in rows if r["recovery_probability"] >= minimum_confidence]
    if not include_abstained: rows = [r for r in rows if r["recommendation"] != "ABSTAIN"]
    return {"success": True, "data": rows[:limit], "meta": {"run_id": run.id, "is_mock": True}}
