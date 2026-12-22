from app.schemas.common import ApiResponse
from app.schemas.responses import Attachment
from app.schemas.ticket import TicketRead
from datetime import datetime, timezone
import uuid, hashlib
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.dependencies import get_db, get_current_user
from app.models import Ticket, TicketEvidence, AuditLog, Finding
from app.schemas.ticket import TicketCreate, TicketUpdate
from app.storage.evidence_store import save_evidence
from app.config import settings

router = APIRouter(prefix="/tickets", tags=["tickets"])
from fastapi import Header, Response
from fastapi.encoders import jsonable_encoder
from app.core.events import event
from app.dependencies import scope
from app.models import User
from app.models.ticket import Recovery
from app.recovery import reconcile
from app.storage.evidence_store import checked_bytes,validate_upload

ALLOWED_TRANSITIONS={
 "OPEN":{"ASSIGNED","IN_PROGRESS","BLOCKED","REJECTED"},
 "ASSIGNED":{"IN_PROGRESS","BLOCKED","REJECTED"},
 "IN_PROGRESS":{"BLOCKED","REJECTED"},
 "BLOCKED":{"IN_PROGRESS","REJECTED"},
 "REOPENED":{"ASSIGNED","IN_PROGRESS","BLOCKED","REJECTED"}
}

def check(ok,detail="Invalid ticket transition"):
    if not ok: raise HTTPException(409,detail)

def mutable(ticket_id:str,db:Session=Depends(get_db),user=Depends(get_current_user),if_match:int|None=Header(None)):
    t=db.get(Ticket,ticket_id)
    check(if_match is None or t.version==if_match,"Stale version")
    return t,jsonable_encoder(ticket_to_dict(t))

def finish(db,user,state,action,**extra):
    t,previous=state
    t.updated_at=datetime.now(timezone.utc)
    db.flush()
    event(db,user.id,action,"ticket",t.id,{**jsonable_encoder(ticket_to_dict(t)),**extra},previous)
    db.commit()
    return {"success":True,"data":ticket_to_dict(t),"meta":{"is_mock":settings.integration_mode=="mock"}}

@router.get("",response_model=ApiResponse[list[TicketRead]],response_model_exclude_unset=True)
def list_tickets(status: str | None = None, team: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    team=scope(user,team)
    query = db.query(Ticket)
    if status: query = query.filter(Ticket.status == status.upper())
    if team: query = query.filter(Ticket.owner_team == team.upper())
    rows = query.order_by(Ticket.created_at.desc()).all()
    return {"success": True, "data": [ticket_to_dict(r) for r in rows], "meta": {"total": len(rows), "is_mock": settings.integration_mode == "mock"}}


@router.post("", status_code=201,response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    scope(user,payload.owner_team)
    if not payload.feeder_id.strip() or (payload.dtr_id and payload.group_id): raise HTTPException(422,"Choose one scope")
    if payload.finding_id:
        finding=db.get(Finding,payload.finding_id)
        if not finding: raise HTTPException(404,"Unknown finding")
        check((finding.feeder_id,finding.dtr_id,finding.group_id,finding.assigned_team)==(payload.feeder_id,payload.dtr_id,payload.group_id,payload.owner_team),"Finding mismatch")
    existing=db.query(Ticket).filter_by(feeder_id=payload.feeder_id,dtr_id=payload.dtr_id,group_id=payload.group_id).first()
    if existing:
        scope(user,existing.owner_team)
        return {"success":True,"data":ticket_to_dict(existing),"meta":{"duplicate":True}}
    stable=hashlib.sha256(repr((payload.feeder_id,payload.dtr_id,payload.group_id)).encode()).hexdigest()
    if payload.finding_id:
        from app.pipeline.orchestrator import stable_key
        stable=stable_key(finding.feeder_id,finding.group_id or finding.dtr_id,finding.cause_category)
        payload.baseline_gap_kwh=finding.conservative_energy_kwh
    now = datetime.now(timezone.utc)
    ticket = Ticket(id=str(uuid.uuid4()), ticket_number=f"TKT-{uuid.uuid4().hex[:8].upper()}",
                    stable_case_key=stable, feeder_id=payload.feeder_id, dtr_id=payload.dtr_id,
                    group_id=payload.group_id, owner_team=payload.owner_team.upper(),
                    baseline_run_id=finding.run_id if payload.finding_id else None,status="OPEN", priority=payload.priority, baseline_gap_kwh=payload.baseline_gap_kwh,
                    latest_gap_kwh=payload.baseline_gap_kwh, attached_energy_kwh=payload.baseline_gap_kwh,
                    verified_gap_reduction_kwh=0, created_at=now, updated_at=now)
    db.add(ticket); db.flush(); event(db,user.id,"TICKET_CREATED","ticket",ticket.id,jsonable_encoder(ticket_to_dict(ticket))); db.commit()
    db.refresh(ticket)
    return {"success": True, "data": ticket_to_dict(ticket), "meta": {"duplicate": False}}


@router.get("/{ticket_id}",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def get_ticket(ticket_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket: raise HTTPException(404, "Ticket not found")
    return {"success": True, "data": ticket_to_dict(ticket), "meta": {"is_mock": settings.integration_mode == "mock"}}


@router.patch("/{ticket_id}",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def update_ticket(ticket_id:str,payload:TicketUpdate,state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    t,_=state
    check(payload.version is None or t.version==payload.version,"Stale version")
    check(t.status in ALLOWED_TRANSITIONS and payload.closure_reason is None)
    if payload.status is not None:
        target=payload.status.upper()
        check(target in ALLOWED_TRANSITIONS[t.status])
        t.status=target
    if payload.assigned_user_id:
        assignee=db.get(User,payload.assigned_user_id)
        check(assignee and assignee.is_active and assignee.team==t.owner_team and assignee.role.value==t.owner_team+"_OFFICER","Invalid team assignment")
        t.assigned_user_id=assignee.id
    check(t.status!="ASSIGNED" or t.assigned_user_id)
    if payload.priority is not None: t.priority=payload.priority
    check(jsonable_encoder(ticket_to_dict(t))!=state[1],"No changes")
    return finish(db,user,state,"TICKET_STATUS_CHANGED")

@router.post("/{ticket_id}/intervention",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def intervene(ticket_id:str,reason:str=Form(...),state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    t,_=state
    check(t.status=="IN_PROGRESS" and not t.intervention_at and reason.strip())
    t.intervention_at=datetime.now(timezone.utc)
    return finish(db,user,state,"INTERVENTION_RECORDED",reason=reason.strip())

@router.post("/{ticket_id}/evidence",response_model=ApiResponse[Attachment],response_model_exclude_unset=True)
async def upload_evidence(ticket_id:str,evidence_type:str=Form("PHOTO"),description:str|None=Form(None),file:UploadFile=File(...),state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    ticket,_=state
    check(ticket.status not in ("CLOSED","REJECTED"))
    limit=settings.max_upload_size_mb*1024*1024
    data=await file.read(limit+1)
    if len(data)>limit: raise HTTPException(413,"Upload too large")
    validate_upload(file.filename,file.content_type,evidence_type,data)
    path,stored,digest=save_evidence(ticket.id,data,file.filename,settings.data_path)
    evidence = TicketEvidence(id=str(uuid.uuid4()), ticket_id=ticket.id, evidence_type=evidence_type,
                              original_filename=file.filename or "evidence", stored_filename=stored,
                              file_path=str(path), sha256=digest, description=description,
                              uploaded_by=user.id, uploaded_at=datetime.now(timezone.utc))
    try:
        db.add(evidence)
        finish(db,user,state,"EVIDENCE_UPLOADED",evidence_id=evidence.id,sha256=digest)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"success": True, "data": {"id": evidence.id,"version":ticket.version, "sha256": digest, "original_filename": evidence.original_filename}, "meta": {"is_mock": settings.integration_mode == "mock"}}


@router.get("/{ticket_id}/evidence",response_model=ApiResponse[list[Attachment]],response_model_exclude_unset=True)
def evidence_list(ticket_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.query(TicketEvidence).filter(TicketEvidence.ticket_id == ticket_id).all()
    return {"success": True, "data": [{"id": r.id, "evidence_type": r.evidence_type, "original_filename": r.original_filename, "sha256": r.sha256, "uploaded_at": r.uploaded_at} for r in rows], "meta": {"is_mock": settings.integration_mode == "mock"}}


@router.get("/{ticket_id}/evidence/{evidence_id}",response_class=Response,responses={200:{"content":{"application/octet-stream":{"schema":{"type":"string","format":"binary"}}}}})
def download_evidence(ticket_id: str, evidence_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    evidence = db.query(TicketEvidence).filter(TicketEvidence.id == evidence_id, TicketEvidence.ticket_id == ticket_id).first()
    if not evidence: raise HTTPException(404, "Evidence not found")
    return Response(checked_bytes(evidence),media_type="application/octet-stream",headers={"Content-Disposition":f'attachment; filename="{evidence.id}"',"X-Content-Type-Options":"nosniff"})

def supporting(db,t):
    check(t.intervention_at,"Record an intervention first")
    rows=db.query(TicketEvidence).filter(TicketEvidence.ticket_id==t.id,TicketEvidence.uploaded_at>=t.intervention_at).all()
    check(rows,"Current intervention evidence required")
    for row in rows: checked_bytes(row)
    return [r.id for r in rows]

@router.post("/{ticket_id}/verify",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def request_verification(ticket_id:str,state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    t,_=state
    check(t.status=="IN_PROGRESS")
    ids=supporting(db,t)
    t.status="PENDING_VERIFICATION"
    return finish(db,user,state,"VERIFICATION_REQUESTED",evidence_ids=ids)

@router.post("/{ticket_id}/close",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def close_ticket(ticket_id:str,reason:str=Form(...),verification_run_id:str|None=Form(None),state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    t,_=state
    check(t.status=="PENDING_VERIFICATION" and reason.strip())
    ids=supporting(db,t)
    proof=reconcile(db,t,verification_run_id)
    t.status="CLOSED"
    t.closure_reason=reason.strip()
    t.verification_run_id=verification_run_id
    t.closed_at=datetime.now(timezone.utc)
    return finish(db,user,state,"TICKET_CLOSED",evidence_ids=ids,**proof)

@router.post("/{ticket_id}/reopen",response_model=ApiResponse[TicketRead],response_model_exclude_unset=True)
def reopen_ticket(ticket_id:str,reason:str=Form(...),state=Depends(mutable),db:Session=Depends(get_db),user=Depends(get_current_user)):
    t,_=state
    check(t.status in ("PENDING_VERIFICATION","CLOSED","REJECTED") and reason.strip())
    if credit:=db.get(Recovery,t.id): db.delete(credit)
    t.status="REOPENED"
    t.closed_at=t.intervention_at=t.closure_reason=t.verification_run_id=None
    t.latest_gap_kwh=t.baseline_gap_kwh
    t.verified_gap_reduction_kwh=0
    return finish(db,user,state,"TICKET_REOPENED",reason=reason.strip())

def ticket_to_dict(t):
    return {"id": t.id, "ticket_number": t.ticket_number, "stable_case_key": t.stable_case_key, "feeder_id": t.feeder_id,
            "dtr_id": t.dtr_id, "group_id": t.group_id, "owner_team": t.owner_team, "assigned_user_id": t.assigned_user_id,
            "status": t.status, "priority": t.priority, "baseline_gap_kwh": t.baseline_gap_kwh,
            "latest_gap_kwh": t.latest_gap_kwh, "attached_energy_kwh": t.attached_energy_kwh,
            "verified_gap_reduction_kwh": t.verified_gap_reduction_kwh, "created_at": t.created_at,
            "updated_at": t.updated_at, "intervention_at": t.intervention_at, "closed_at": t.closed_at,
            "closure_reason": t.closure_reason, "baseline_run_id": t.baseline_run_id,
            "verification_run_id": t.verification_run_id, "version": t.version}
