from app.schemas.common import ApiResponse
from app.schemas.adjusted_loss import AdjustedLossRead
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies import get_db
from app.models import Ticket
from app.api.routes.feeders import resolve_run
from app.storage.result_store import ResultStore
from app.config import settings

router = APIRouter(prefix="/adjusted-loss", tags=["adjusted-loss"])


def accounting(db: Session, run_id: str, feeder_id: str | None = None):
    run = resolve_run(db, run_id)
    feeders = ResultStore(settings.data_path).read(run.id, "feeders")
    if feeder_id:
        feeders = [r for r in feeders if r["feeder_id"] == feeder_id]
        if not feeders: raise HTTPException(404, "Feeder not found")
    fid = feeder_id or None
    from app.models.ticket import Recovery
    from app.recovery import subject
    from app.models import PipelineRun
    # Use the first registered baseline for each scope, within this dataset.
    candidates=db.query(Ticket).join(PipelineRun,Ticket.baseline_run_id==PipelineRun.id).filter(
        PipelineRun.status=="COMPLETED",PipelineRun.dataset_mode==run.dataset_mode,
        PipelineRun.integration_mode==run.integration_mode,PipelineRun.dataset_version==run.dataset_version,
        PipelineRun.started_at<=run.started_at,Ticket.status!="REJECTED").order_by(Ticket.created_at,Ticket.id)
    unique={}
    occupied=set()
    for t in candidates:
        if fid and t.feeder_id!=fid: continue
        members={t.dtr_id}
        if t.group_id:
            baseline=resolve_run(db,t.baseline_run_id)
            members={a["dtr_id"] for a in ResultStore(settings.data_path).read(baseline.id,"transformers") if a.get("group_id")==t.group_id}
            if not members: raise HTTPException(409,"Cannot establish group membership")
        assets={(t.feeder_id,m) for m in members}
        if occupied.intersection(assets): continue
        occupied.update(assets)
        unique.setdefault(subject(t),t)
    tickets=list(unique.values())
    credits={c.ticket_id:c for c in db.query(Recovery)}
    feeder = feeders[0] if fid and feeders else None
    if feeder:
        original = feeder
        original_atc = original["atc_loss_pct"] if original["collection_efficiency_pct"] is not None else None
    else:
        original = {"atc_loss_pct": None, "input_energy_kwh": sum(r["input_energy_kwh"] for r in feeders), "billed_energy_kwh": sum(r["billed_energy_kwh"] for r in feeders), "collection_efficiency_pct": None}
        original_atc = None
    identified = sum(t.attached_energy_kwh for t in tickets)
    desk = sum(t.attached_energy_kwh for t in tickets if t.owner_team == "DESK")
    engineering = sum(t.attached_energy_kwh for t in tickets if t.owner_team == "ENGINEERING")
    registry = sum(t.attached_energy_kwh for t in tickets if t.owner_team == "REGISTRY")
    vigilance = sum(t.attached_energy_kwh for t in tickets if t.owner_team == "VIGILANCE" and t.status not in ("CLOSED", "REJECTED"))
    under = sum(t.attached_energy_kwh for t in tickets if t.status in ("ASSIGNED", "IN_PROGRESS", "PENDING_VERIFICATION"))
    blocked = sum(t.attached_energy_kwh for t in tickets if t.status == "BLOCKED")
    verified = sum(credits[t.id].amount for t in tickets if t.status=="CLOSED" and t.id in credits and credits[t.id].run_id==t.verification_run_id and credits[t.id].amount==t.verified_gap_reduction_kwh)
    unresolved = max(0, identified - verified)
    from collections import Counter
    statuses = dict(Counter(t.status for t in tickets)); teams = dict(Counter(t.owner_team for t in tickets))
    return {
        "feeder_id": fid or "ALL", "original_atc_loss_pct": original_atc,
        "original_input_energy_kwh": original["input_energy_kwh"], "original_billed_energy_kwh": original["billed_energy_kwh"],
        "original_collection_efficiency_pct": original["collection_efficiency_pct"],
        "identified_energy_gaps_kwh": identified, "desk_energy_kwh": desk, "engineering_energy_kwh": engineering,
        "registry_energy_kwh": registry, "open_vigilance_energy_kwh": vigilance,
        "energy_under_intervention_kwh": under, "blocked_energy_kwh": blocked, "unresolved_energy_kwh": unresolved,
        "verified_gap_reduction_kwh": verified, "remaining_unresolved_kwh": unresolved,
        "tickets_by_status": statuses, "tickets_by_team": teams,
        "warning": "Intervention accounting is not an official AT&C loss reduction."
    }


@router.get("",response_model=ApiResponse[AdjustedLossRead],response_model_exclude_unset=True)
def adjusted_loss(run_id: str | None = None, db: Session = Depends(get_db)):
    run=resolve_run(db,run_id)
    run_id=run.id
    return {"success": True, "data": accounting(db, run_id), "meta": {"run_id": run_id, "is_mock": run.integration_mode == "mock"}}


@router.get("/{feeder_id}",response_model=ApiResponse[AdjustedLossRead],response_model_exclude_unset=True)
def feeder_adjusted_loss(feeder_id: str, run_id: str | None = None, db: Session = Depends(get_db)):
    run=resolve_run(db,run_id)
    run_id=run.id
    data = accounting(db, run_id, feeder_id)
    return {"success": True, "data": data, "meta": {"run_id": run_id, "is_mock": run.integration_mode == "mock"}}
