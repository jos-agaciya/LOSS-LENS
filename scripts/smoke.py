"""Launch the platform startup script twice against a private temporary database."""
import os, socket, tempfile, subprocess, sys, time, signal
from pathlib import Path
import httpx

def smoke():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        env=dict(os.environ,APP_ENV="development",DEMO_MODE="true",HOST="127.0.0.1",PORT=str(port),
                 DATA_DIR=tmp,DATABASE_URL="sqlite:///"+(Path(tmp)/"verify.db").as_posix(),
                 INTEGRATION_MODE="mock",DATASET_MODE="simulated",JWT_SECRET_KEY=os.urandom(32).hex())
        for _ in range(2):
            subprocess.run([sys.executable,"-m","alembic","upgrade","head"],env=env,check=True)
        windows=os.name=="nt"
        command=["cmd.exe","/d","/c",r"scripts\start.bat"] if windows else ["bash","scripts/start.sh"]
        with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/v1/",trust_env=False,timeout=10) as c:
            for restart in (False,True):
                stop=Path(tmp)/str(restart)
                proc=subprocess.Popen(command+["--stop-file",str(stop)],env=env,start_new_session=not windows,
                        creationflags=subprocess.CREATE_NO_WINDOW if windows else 0)
                try:
                    for _ in range(100):
                        if proc.poll() is not None: raise RuntimeError("Server exited")
                        try:
                            assert c.get("health").status_code==200
                            break
                        except httpx.TransportError: time.sleep(.2)
                    else: raise RuntimeError("Startup timeout")
                    def login(role):
                        token=c.post("auth/login",json={"username":role,"password":role.title()+"@123"}).raise_for_status().json()["data"]["access_token"]
                        return {"Authorization":"Bearer "+token}
                    h=login("admin")
                    if restart:
                        assert c.get(link,headers=h).content==b"field report"
                        assert c.get(path,headers=h).json()["data"]["version"]==5
                        print("Restart persistence OK")
                        continue
                    assert c.post("pipeline/run",json={}).status_code==401
                    assert c.post("pipeline/run",headers=login("viewer"),json={}).status_code==403
                    assert c.get("pipeline/runs",headers=h).json()["data"]==[]
                    rid=c.post("pipeline/run",headers=h,json={}).raise_for_status().json()["data"]["run_id"]
                    for _ in range(100):
                        detail=c.get("pipeline/runs/"+rid,headers=h).json()["data"]
                        if detail["status"]=="COMPLETED": break
                        time.sleep(.1)
                    assert detail["status"]=="COMPLETED" and detail["created_by"]
                    t=next(t for t in c.get("tickets",headers=h).json()["data"] if t["dtr_id"]=="DTR-001")
                    path="tickets/"+t["id"]
                    c.patch(path,headers=h,json={"status":"IN_PROGRESS"}).raise_for_status()
                    c.post(path+"/intervention",headers=h,data={"reason":"smoke"}).raise_for_status()
                    eid=c.post(path+"/evidence",headers=h,data={"evidence_type":"REPORT"},files={"file":("report.txt",b"field report","text/plain")}).raise_for_status().json()["data"]["id"]
                    link=path+"/evidence/"+eid
                    c.post(path+"/verify",headers=h).raise_for_status()
                    assert c.post(path+"/close",headers=h,data={"reason":"old","verification_run_id":rid}).status_code==409
                    assert c.get("adjusted-loss/FDR-001",headers=h).json()["data"]["remaining_unresolved_kwh"]==390
                    assert len(c.get("audit/ticket/"+t["id"],headers=h).json()["data"])==5
                    print("HTTP smoke OK",flush=True)
                finally:
                    stop.touch()
                    assert proc.wait(timeout=20)==0

if __name__=="__main__": smoke()
