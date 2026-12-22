from datetime import datetime,timezone
from fastapi import HTTPException
from app.models import PipelineRun, AuditLog, Ticket
from app.models.ticket import Recovery
from app.storage.result_store import ResultStore,verify
from app.pipeline.orchestrator import stable_key
from app.config import settings
import math

def require(condition):
    if not condition:
        raise HTTPException(409,"Comparable verified observations required")

def subject(t):
    return (t.feeder_id,"group" if t.group_id else "dtr",t.group_id or t.dtr_id)

def observation(run,t):
    verify(run)
    store=ResultStore(settings.data_path)
    rows=[f for f in store.read(run.id,"findings") if f["feeder_id"]==t.feeder_id and
          f.get("dtr_id")==t.dtr_id and f.get("group_id")==t.group_id]
    require(len(rows)==1)
    f=rows[0]
    require(f["run_id"]==run.id and f["assigned_team"]==t.owner_team and
            stable_key(t.feeder_id,t.group_id or t.dtr_id,f["cause_category"])==t.stable_case_key)
    require(f.get("unit")=="kWh" and f.get("quality_valid") is True and f.get("observed") is True and
            isinstance(f.get("observation_id"),str) and f["observation_id"].strip())
    quality=[q for q in store.read(run.id,"data_quality") if q["feeder_id"]==t.feeder_id]
    require(len(quality)==1 and quality[0]["billing_alignment_status"]=="ALIGNED" and
            quality[0]["invalid_records"]==quality[0]["duplicate_records"]==0 and quality[0]["record_count"]>0)
    assets=[a for a in store.read(run.id,"transformers") if a["feeder_id"]==t.feeder_id and
            (a["group_id"]==t.group_id if t.group_id else a["dtr_id"]==t.dtr_id)]
    require(assets and all(a["resolvability_status"]==("GROUP_RESOLVABLE" if t.group_id else "RESOLVABLE") for a in assets))
    values=[f.get(k) for k in ("gap_lower_kwh","conservative_energy_kwh","gap_upper_kwh","attribution_limit_kwh")]
    require(all(isinstance(v,(float,int)) and math.isfinite(v) and v>=0 for v in values))
    lo,gap,hi,limit=values
    require(lo<=gap<=hi and lo<hi)
    return f,sorted(a["dtr_id"] for a in assets)

def reconcile(db,t,rid):
    require(t.intervention_at and t.baseline_run_id and rid and bool(t.group_id)!=bool(t.dtr_id))
    recorded=db.query(AuditLog).filter_by(resource_id=t.id,action="INTERVENTION_RECORDED").all()
    require(any(e.actor_id and e.actor_id!="SYSTEM" and e.new_state.get("intervention_at")==t.intervention_at.isoformat() for e in recorded))
    base,post=db.get(PipelineRun,t.baseline_run_id),db.get(PipelineRun,rid)
    require(base and post and base.status==post.status=="COMPLETED" and base.completed_at and post.completed_at)
    require(all(getattr(base,k)==getattr(post,k) for k in ("dataset_mode","integration_mode","dataset_version","schema_version","module_versions")))
    require(base.analysis_start<base.analysis_end<=base.started_at<=base.completed_at<=t.intervention_at<=post.analysis_start<post.analysis_end<=post.started_at<=post.completed_at<=datetime.now(timezone.utc))
    require(base.analysis_end-base.analysis_start==post.analysis_end-post.analysis_start)
    before,members=observation(base,t)
    after,other=observation(post,t)
    require(members==other and before["observation_id"]!=after["observation_id"] and before["gap_lower_kwh"]>after["gap_upper_kwh"])
    require(t.attached_energy_kwh==t.baseline_gap_kwh==before["conservative_energy_kwh"])
    gap=after["conservative_energy_kwh"]
    amount=max(0,t.baseline_gap_kwh-gap)
    require(0<amount<=min(before["attribution_limit_kwh"],after["attribution_limit_kwh"]))
    for e in db.query(AuditLog).filter_by(action="TICKET_CLOSED"):
        data=e.new_state or {}
        require(data.get("observation_id")!=after["observation_id"])
    for other_ticket in db.query(Ticket).filter(Ticket.id!=t.id,Ticket.feeder_id==t.feeder_id,Ticket.baseline_run_id.isnot(None),Ticket.status!="REJECTED"):
        if other_ticket.dtr_id in members or (other_ticket.group_id and other_ticket.group_id==t.group_id):
            require(False)
        if other_ticket.group_id:
            prior=db.get(PipelineRun,other_ticket.baseline_run_id)
            require(prior and prior.status=="COMPLETED")
            verify(prior)
            group_members={a["dtr_id"] for a in ResultStore(settings.data_path).read(prior.id,"transformers") if a["group_id"]==other_ticket.group_id}
            require(group_members and group_members.isdisjoint(members))
    db.add(Recovery(ticket_id=t.id,scope=str(subject(t)),observation_id=after["observation_id"],run_id=rid,amount=amount))
    t.latest_gap_kwh=gap
    t.verified_gap_reduction_kwh=amount
    return {"observation_id":after["observation_id"],"members":members}
