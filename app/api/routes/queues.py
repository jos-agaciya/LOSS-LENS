from app.schemas.common import ApiResponse
from app.schemas.responses import Queue
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.dependencies import get_db,get_current_user,scope
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.models import Ticket
from app.config import settings

router = APIRouter(prefix="/queues", tags=["queues"])


@router.get("",response_model=ApiResponse[list[Queue]],response_model_exclude_unset=True)
def queues(team: str | None = None, run_id: str | None = None, db: Session = Depends(get_db),user=Depends(get_current_user)):
    team=scope(user,team)
    run = resolve_run(db, run_id)
    findings = ResultStore(settings.data_path).read(run.id, "findings")
    if team: findings = [r for r in findings if r["assigned_team"] == team.upper()]
    data = []
    for finding in findings:
        if finding["cause_category"]=="SUSPECTED_NTL" and run.schema_version=="1.0":
            raise HTTPException(409,"Archived hypotheses require independent review")
        ticket = db.query(Ticket).filter(Ticket.stable_case_key == __import__("hashlib").sha256(f"{finding.get('group_id') or finding.get('dtr_id') or finding['feeder_id']}:{finding['cause_category']}".encode()).hexdigest()[:24]).first()
        data.append({"finding": finding, "ticket": {"id": ticket.id, "ticket_number": ticket.ticket_number, "status": ticket.status} if ticket and ticket.owner_team==finding["assigned_team"] else None})
    return {"success": True, "data": data, "meta": {"run_id": run.id, "is_mock": True}}


@router.get("/{team}",response_model=ApiResponse[list[Queue]],response_model_exclude_unset=True)
def queue_team(team: str, run_id: str | None = None, db: Session = Depends(get_db),user=Depends(get_current_user)):
    return queues(team.upper(), run_id, db,user)
