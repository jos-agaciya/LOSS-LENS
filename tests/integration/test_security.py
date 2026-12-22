from datetime import datetime, timezone, timedelta
import hashlib, time, jwt, pytest
from app.config import settings
from app.database.connection import SessionLocal,engine
from app.models import PipelineRun,Ticket,AuditLog,TicketEvidence,Finding,User
from app.core.enums import TicketStatus
from app.integrations.mocks.mock_ai import MockAI
from app.main import app
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from scripts.seed_demo import seed

api="/api/v1"
roles="admin analyst desk engineering vigilance registry auditor viewer".split()

@pytest.fixture(scope="module")
def headers(client):
    return {r:{"Authorization":"Bearer "+client.post(api+"/auth/login",json={"username":r,"password":r.title()+"@123"}).json()["data"]["access_token"]} for r in roles}

def run(client,h,**kw):
    response=client.post(api+"/pipeline/run",headers=h,json=kw)
    assert response.status_code==202,response.text
    rid=response.json()["data"]["run_id"]
    for _ in range(150):
        item=client.get(api+"/pipeline/runs/"+rid,headers=h).json()["data"]
        if item["status"] in ("COMPLETED","FAILED"): return item
        time.sleep(.02)
    pytest.fail("Pipeline timeout")

@pytest.fixture(scope="module")
def baseline(client,headers):
    result=run(client,headers["analyst"],seed=42,analysis_start="2025-01-01T00:00:00Z",analysis_end="2025-01-02T00:00:00Z")
    assert result["status"]=="COMPLETED"
    return result

@pytest.fixture(scope="module")
def desk(client,headers,baseline):
    return next(t for t in client.get(api+"/tickets",headers=headers["desk"]).json()["data"] if t["dtr_id"]=="DTR-001")

@pytest.mark.parametrize("route",[r for r in app.routes if isinstance(r,APIRoute) and r.name not in ("health","login")],ids=lambda r:r.name)
def test_missing_token(client,route):
    assert client.request(next(iter(route.methods)),route.path).status_code==401

@pytest.mark.parametrize("role",roles)
def test_permissions(client,headers,desk,role):
    h=headers[role]
    ticket="/tickets/"+desk["id"]
    forbidden=[]
    if role not in ("admin","analyst"):
        forbidden.extend([("POST","/pipeline/run"),("POST",ticket+"/close"),("POST",ticket+"/reopen")])
    if role not in ("admin","auditor"):
        forbidden.extend([("GET","/audit"),("GET","/audit/ticket/x")])
    if role!="admin": forbidden.append(("GET","/demo/status"))
    if role not in ("admin","analyst","desk"):
        forbidden.extend([("PATCH",ticket),("POST","/tickets")]+[("POST",ticket+"/"+s) for s in ("verify","intervention","evidence")])
        if role!="auditor":
            forbidden.extend([("GET",ticket),("GET",ticket+"/evidence"),("GET",ticket+"/evidence/x"),("GET","/queues/DESK"),("GET","/tickets?team=DESK")])
    def snapshot():
        with SessionLocal() as db:
            return [db.query(m).count() for m in (PipelineRun,AuditLog,Ticket,TicketEvidence)]+[db.get(Ticket,desk["id"]).version,set(settings.data_path.rglob("*"))]
    before=snapshot()
    for method,path in forbidden:
        r=client.request(method,api+path,headers=h,json={"owner_team":"DESK","feeder_id":"FDR-001"})
        assert r.status_code==403,(method,path,r.text)
    assert before==snapshot()
    if role in roles[2:6]:
        for t in client.get(api+"/tickets",headers=h).json()["data"]: assert t["owner_team"]==role.upper()

def test_tokens(client):
    assert client.post(api+"/auth/login",json={"username":"admin","password":"bad"}).status_code==401
    for token in ("invalid",jwt.encode({"sub":"admin","exp":1},settings.secret_key),jwt.encode({"sub":"admin"},settings.secret_key)):
        assert client.get(api+"/auth/me",headers={"Authorization":"Bearer "+token}).status_code==401

@pytest.mark.parametrize("body,status",[({"dataset_mode":"real"},503),({"integration_mode":"integrated"},503),({"analysis_start":"2026-01-01"},422),({"analysis_start":"2030-01-01T00:00:00Z"},422)])
def test_modes(client,headers,body,status):
    assert client.post(api+"/pipeline/run",headers=headers["admin"],json=body).status_code==status

def test_determinism(client,headers,baseline):
    h=headers["analyst"]
    again=run(client,h,analysis_start=baseline["analysis_start"],analysis_end=baseline["analysis_end"])
    assert again["dataset_hash"]==baseline["dataset_hash"] and again["run_id"]!=baseline["run_id"]
    assert again["created_by"]==client.get(api+"/auth/me",headers=h).json()["data"]["id"]
    with SessionLocal() as db:
        for row in (baseline,again):
            assert db.query(Finding).filter_by(run_id=row["run_id"]).count()==16
            assert db.query(AuditLog).filter_by(resource_id=row["run_id"],actor_id=row["created_by"]).count()==2
    def data(r):
        return [{k:v for k,v in a.items() if k!="run_id"} for a in client.get(api+"/feeders",params={"run_id":r["run_id"]},headers=h).json()["data"]]
    assert data(again)==data(baseline)
    assert data(again)[0]["ranking_score"]==9200
    directory=settings.data_path/"runs"/again["run_id"]
    m=again["output_manifest"]
    assert hashlib.sha256((directory/"manifest.json").read_bytes()).hexdigest()==m["manifest_file_sha256"]!=m["manifest_sha256"]
    for item in m["files"].values(): assert hashlib.sha256((directory/item["file"]).read_bytes()).hexdigest()==item["sha256"]
    p=directory/"evaluation.json"
    old=p.read_bytes()
    try:
        p.write_bytes(b"broken")
        assert client.get(api+"/feeders",headers=h).status_code==409
    finally: p.write_bytes(old)

def test_failure(client,headers,baseline,monkeypatch):
    h=headers["admin"]
    previous=client.get(api+"/feeders",headers=h).json()["meta"]["run_id"]
    monkeypatch.setattr(MockAI,"analyse",lambda *a:{})
    bad=run(client,h)
    assert bad["status"]=="FAILED"
    assert client.get(api+"/feeders",headers=h).json()["meta"]["run_id"]==previous
    assert client.get(api+"/feeders",params={"run_id":bad["run_id"]},headers=h).status_code==409

def test_reads(client,headers,desk):
    h=headers["admin"]
    for route in app.routes:
        if not isinstance(route,APIRoute) or "GET" not in route.methods or "evidence_id" in route.path: continue
        path=route.path.format(feeder_id="FDR-001",ticket_id=desk["id"],team="DESK",dtr_id="DTR-001",resource_type="ticket",resource_id=desk["id"],run_id=desk["baseline_run_id"])
        response=client.get(path,headers=h)
        assert response.status_code==200,(path,response.text)
    for dtr in ("017","024"):
        t=client.get(api+"/transformers/DTR-"+dtr,headers=h).json()["data"]
        assert t["estimated_input_energy_kwh"] is t["lower_bound_kwh"] is t["upper_bound_kwh"] is t["conservative_excess_energy_kwh"] is None
        assert "SUSPECTED_NTL" not in t["cause_hypotheses"]
        if dtr=="017": assert t["group_id"] and t["resolvability_status"]=="GROUP_RESOLVABLE"

@pytest.mark.parametrize("status",list(TicketStatus))
def test_patch_bypass(client,headers,status):
    h=headers["admin"]
    body={"feeder_id":"manual-"+status.value,"owner_team":"DESK"}
    first=client.post(api+"/tickets",json=body,headers=h).json()["data"]
    assert client.post(api+"/tickets",json=body,headers=h).json()["data"]["id"]==first["id"]
    with SessionLocal() as db:
        db.get(Ticket,first["id"]).status=status.value
        db.commit()
    for target in ("CLOSED","PENDING_VERIFICATION","REOPENED"):
        assert client.patch(api+"/tickets/"+first["id"],headers=h,json={"status":target}).status_code==409

@pytest.mark.parametrize("name,mime,data,kind,code",[("../x.txt","text/plain",b"x","NOTE",422),("x.exe","text/plain",b"x","NOTE",422),("x.txt","text/plain",b"x","INVALID",422),("x.png","image/png",b"x","PHOTO",422),("x.txt","text/plain",b"x"*1048577,"NOTE",413)],ids=["path","suffix","kind","signature","oversized"])
def test_files(client,headers,desk,monkeypatch,name,mime,data,kind,code):
    monkeypatch.setattr(settings,"max_upload_size_mb",1)
    assert client.post(api+"/tickets/"+desk["id"]+"/evidence",headers=headers["desk"],files={"file":(name,data,mime)},data={"evidence_type":kind}).status_code==code

def test_lifecycle(client,headers,monkeypatch,tmp_path):
    from sqlalchemy import create_engine
    from app.database.base import Base
    local=create_engine("sqlite:///"+(tmp_path/"local.db").as_posix())
    Base.metadata.create_all(local)
    monkeypatch.setattr(settings,"data_dir",str(tmp_path))
    SessionLocal.configure(bind=local)
    try:
        seed()
        seed()
        with SessionLocal() as db: assert db.query(User).count()==8
        lifecycle(client,headers,monkeypatch,local)
    finally:
        SessionLocal.configure(bind=engine)
        local.dispose()

def lifecycle(client,headers,monkeypatch,local):
    h=headers["admin"]
    officer=headers["desk"]
    original=MockAI.analyse
    sample={"gap":120.0}
    def observations(self,processed,physics,seed):
        out=original(self,processed,physics,seed)
        f=out["findings"][0]
        gap=sample["gap"]
        f.update(conservative_energy_kwh=gap,observed=True,quality_valid=True,gap_lower_kwh=gap-2,
                 gap_upper_kwh=gap+2,attribution_limit_kwh=120.,observation_id=processed["analysis_start"])
        f.update(sample.get("override",{}))
        return out
    monkeypatch.setattr(MockAI,"analyse",observations)
    def collect(duration=.05):
        end=datetime.now(timezone.utc)
        item=run(client,h,analysis_start=(end-timedelta(seconds=duration)).isoformat(),analysis_end=end.isoformat())
        assert item["status"]=="COMPLETED",item
        return item["run_id"]
    base=collect()
    rows=client.get(api+"/tickets",headers=h).json()["data"]
    t=next(t for t in rows if t["dtr_id"]=="DTR-001")
    path=api+"/tickets/"+t["id"]
    uid=client.get(api+"/auth/me",headers=officer).json()["data"]["id"]
    assert client.patch(path,headers=h,json={"status":"ASSIGNED","assigned_user_id":"invalid"}).status_code==409
    assert client.patch(path,headers=h,json={"status":"ASSIGNED","assigned_user_id":uid}).json()["data"]["version"]==2
    assert client.patch(path,headers={**h,"If-Match":"1"},json={"status":"IN_PROGRESS"}).status_code==409
    assert client.patch(path,headers=h,json={"status":"IN_PROGRESS","version":1}).status_code==409
    assert client.patch(path,headers=officer,json={"status":"IN_PROGRESS","version":2}).json()["data"]["version"]==3
    assert client.post(path+"/verify",headers=officer).status_code==409
    assert client.post(path+"/intervention",headers=officer,data={"reason":"Controlled repair"}).json()["data"]["version"]==4
    assert client.post(path+"/verify",headers=officer).status_code==409
    assert client.post(path+"/close",headers=h,data={"reason":"bad","verification_run_id":base}).status_code==409
    content=b"verified field report"
    upload=client.post(path+"/evidence",headers=officer,files={"file":("report.txt",content,"text/plain")},data={"evidence_type":"REPORT"})
    e=upload.json()["data"]
    assert e["version"]==5 and e["sha256"]==hashlib.sha256(content).hexdigest()
    link=path+"/evidence/"+e["id"]
    assert client.get(link,headers=headers["registry"]).status_code==403
    other=next(row for row in rows if row["id"]!=t["id"])
    assert client.get(api+"/tickets/"+other["id"]+"/evidence/"+e["id"],headers=h).status_code==404
    local.dispose()
    with TestClient(app) as restarted:
        assert restarted.get(link,headers=h).content==content
        assert restarted.get(path,headers=h).json()["data"]["version"]==5
    with SessionLocal() as db:
        from pathlib import Path
        file=Path(db.get(TicketEvidence,e["id"]).file_path)
    file.write_bytes(b"broken")
    assert client.get(link,headers=h).status_code==409
    assert client.post(path+"/verify",headers=h).status_code==409
    file.unlink()
    assert client.get(link,headers=h).status_code==404
    file.write_bytes(content)
    assert client.post(path+"/verify",headers=officer).json()["data"]["version"]==6
    def accounting():
        response=client.get(api+"/adjusted-loss/FDR-001",headers=h).json()
        assert response["meta"]["run_id"]
        return response["data"]
    a=accounting()
    assert a["original_atc_loss_pct"]==pytest.approx(24.8)
    assert [a[k+"_kwh"] for k in ("identified_energy_gaps","desk_energy","engineering_energy","registry_energy","open_vigilance_energy","energy_under_intervention","verified_gap_reduction","remaining_unresolved")]==[390,120,105,90,75,120,0,390]
    def close(rid):
        return client.post(path+"/close",headers=h,data={"reason":"Observed reduction","verification_run_id":rid})
    for rid in ("","missing",base,collect()):
        assert close(rid).status_code==409
    for status in ("PENDING","FAILED","RUNNING","CANCELLED"):
        with SessionLocal() as db:
            row=db.get(PipelineRun,base)
            row.status=status
            db.commit()
        assert close(base).status_code==409
    with SessionLocal() as db:
        db.get(PipelineRun,base).status="COMPLETED"
        db.commit()
    sample["gap"]=130.
    assert close(collect()).status_code==409
    sample["gap"]=72.
    assert close(collect(.1)).status_code==409
    for change in ({"quality_valid":False},{"observed":False},{"cause_category":"OTHER"},{"gap_upper_kwh":121.},{"attribution_limit_kwh":40.}):
        sample["override"]=change
        assert close(collect()).status_code==409
    sample["override"]={}
    assert accounting()["remaining_unresolved_kwh"]==390
    rid=collect()
    response=close(rid)
    assert response.status_code==200,response.text
    result=response.json()["data"]
    assert result["latest_gap_kwh"]==72 and result["verified_gap_reduction_kwh"]==48 and result["version"]==7
    assert close(rid).status_code==409
    assert accounting()["remaining_unresolved_kwh"]==342
    reopen=client.post(path+"/reopen",headers=h,data={"reason":"Disputed"}).json()["data"]
    assert reopen["version"]==8 and reopen["closed_at"] is None and reopen["verified_gap_reduction_kwh"]==0
    assert accounting()["remaining_unresolved_kwh"]==390
    events=client.get(api+"/audit/ticket/"+t["id"],headers=headers["auditor"]).json()["data"]
    assert all(e["actor_id"] and e["request_id"] and e["timestamp"].endswith("Z") for e in events)
    assert next(e for e in events if e["action"]=="VERIFICATION_REQUESTED")["previous_state"]["status"]=="IN_PROGRESS"
    assert events[0]["previous_state"]["verification_run_id"]==rid
    assert client.get(link,headers=h).content==content

def test_openapi():
    schema=app.openapi()
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"]=="bearer"
    for path,items in schema["paths"].items():
        for operation in items.values():
            if not path.endswith(("/login","/health")):
                assert operation["security"]==[{"HTTPBearer":[]}]
                assert "403" in operation["responses"]
            assert not any(p["name"].lower()=="authorization" for p in operation.get("parameters",[]))

def test_concurrent_write(client,desk):
    from sqlalchemy.orm.exc import StaleDataError
    with SessionLocal() as first, SessionLocal() as second:
        a=first.get(Ticket,desk["id"])
        b=second.get(Ticket,desk["id"])
        a.priority+=1
        first.commit()
        b.priority+=2
        with pytest.raises(StaleDataError): second.commit()

def test_system_job(client):
    from app.pipeline.orchestrator import PipelineOrchestrator,lock
    end=datetime.now(timezone.utc)
    rid=PipelineOrchestrator().start("simulated","mock",end-timedelta(days=1),end,87,"SYSTEM")
    with lock, SessionLocal() as db:
        run=db.get(PipelineRun,rid)
        assert run.created_by=="SYSTEM" and run.status=="COMPLETED"
        events=db.query(AuditLog).filter_by(resource_id=rid).all()
        assert len(events)==2 and all(e.actor_id=="SYSTEM" and e.request_id==rid for e in events)
        assert run.module_versions["seed"]=="87"
        from app.storage.result_store import ResultStore
        assert ResultStore(settings.data_path).read(rid,"evaluation")["evaluation_dataset_id"]=="MOCK-SIM-87"

def test_legacy_credit_excluded(client,headers,baseline):
    with SessionLocal() as db:
        t=db.query(Ticket).filter_by(dtr_id="DTR-004").first()
        t.status="CLOSED"
        t.verified_gap_reduction_kwh=30
        db.commit()
        try:
            result=client.get(api+"/adjusted-loss/FDR-001",headers=headers["admin"]).json()["data"]
            assert result["remaining_unresolved_kwh"]==390 and result["verified_gap_reduction_kwh"]==0
        finally:
            t.status="OPEN"
            t.verified_gap_reduction_kwh=0
            db.commit()
