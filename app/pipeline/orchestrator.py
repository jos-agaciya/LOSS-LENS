from app.core.events import correlation,event
from app.storage.result_store import digest,verify,sha256_file
from app.integrations.validation import validate
from fastapi import HTTPException
import hashlib
import uuid
import threading
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.models import PipelineRun, Finding, Ticket, AuditLog
from app.integrations.factory import get_adapters
from app.storage.result_store import ResultStore
from app.config import settings

lock = threading.Lock()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stable_key(feeder_id: str, dtr_id: str | None, cause: str) -> str:
    scope = dtr_id or feeder_id
    raw = f"{scope}:{cause}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


class PipelineOrchestrator:
    def run(self, run_id: str) -> None:
        db = SessionLocal()
        run=None
        try:
            run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
            if not run or run.status!="PENDING":
                return
            run.status = "RUNNING"
            run.current_stage = "initialising"
            run.progress_pct = 5
            db.commit()
            start = run.analysis_start.isoformat()
            end = run.analysis_end.isoformat()
            data_adapter, simulator, physics, ai = get_adapters()

            if run.dataset_mode == "simulated" and run.integration_mode=="mock":
                run.current_stage = "simulator"; run.progress_pct = 20; db.commit()
                simulation = simulator.generate(int(run.module_versions["seed"]), start, end)
            else:
                raise RuntimeError("Real adapters unavailable")
            if simulation.get("is_mock") is not True or not simulation.get("dataset_reference"):
                raise ValueError("Invalid simulator provenance")

            run.current_stage = "data_engineering"; run.progress_pct = 35; db.commit()
            processed = data_adapter.process(simulation["dataset_reference"], start, end)
            if processed.get("is_mock") is not True or (processed.get("analysis_start"),processed.get("analysis_end"))!=(start,end):
                raise ValueError("Invalid processed dataset provenance")
            run.current_stage = "physics"; run.progress_pct = 55; db.commit()
            physics_result = physics.calculate(processed)
            if physics_result.get("is_mock") is not True: raise ValueError("Invalid physics provenance")
            run.current_stage = "ai"; run.progress_pct = 75; db.commit()
            payload = ai.analyse(processed, physics_result, int(run.module_versions["seed"]))

            run_id_final = run.id
            for collection in ("feeders", "transformers", "findings", "inspections", "meter_next", "data_quality"):
                for row in payload[collection]:
                    row["run_id"] = run_id_final
            validate(payload,start,end)
            ids={row["finding_id"]:str(uuid.uuid5(uuid.UUID(run.id),row["finding_id"])) for row in payload["findings"]}
            for row in payload["findings"]+payload["inspections"]:
                row["finding_id"]=ids[row["finding_id"]]

            run.current_stage = "publishing"; run.progress_pct = 90; db.commit()
            manifest = ResultStore(settings.data_path).publish(run_id_final, payload)
            run.output_manifest={**manifest,"manifest_sha256":digest(manifest),"manifest_file_sha256":sha256_file(settings.data_path/"runs"/run.id/"manifest.json")}
            verify(run)

            for finding in payload["findings"]:
                db_finding = Finding(
                    id=finding["finding_id"], run_id=run_id_final, feeder_id=finding["feeder_id"],
                    dtr_id=finding.get("dtr_id"), group_id=finding.get("group_id"),
                    cause_category=finding["cause_category"], assigned_team=finding["assigned_team"],
                    conservative_energy_kwh=finding["conservative_energy_kwh"], confidence=finding["confidence"],
                    priority=finding["priority"], description=finding["description"],
                    analysis_start=run.analysis_start, analysis_end=run.analysis_end,
                    provenance={"is_mock": True, "source_module": finding["source_module"]},
                    created_at=utcnow(),
                )
                db.add(db_finding)

                case_key = stable_key(finding["feeder_id"], finding.get("group_id") or finding.get("dtr_id"), finding["cause_category"])
                existing = db.query(Ticket).filter(Ticket.stable_case_key == case_key).first()
                if not existing:
                    existing=db.query(Ticket).filter_by(feeder_id=finding["feeder_id"],dtr_id=finding.get("dtr_id"),group_id=finding.get("group_id")).first()
                if not existing:
                    number = f"TKT-{uuid.uuid4().hex[:8].upper()}"
                    ticket = Ticket(
                        id=str(uuid.uuid4()), ticket_number=number, stable_case_key=case_key,
                        feeder_id=finding["feeder_id"], dtr_id=finding.get("dtr_id"),
                        group_id=finding.get("group_id"), owner_team=finding["assigned_team"],
                        status="OPEN", priority=finding["priority"],
                        baseline_gap_kwh=finding["conservative_energy_kwh"],
                        latest_gap_kwh=finding["conservative_energy_kwh"],
                        attached_energy_kwh=finding["conservative_energy_kwh"],
                        verified_gap_reduction_kwh=0, created_at=utcnow(), updated_at=utcnow(),
                        baseline_run_id=run_id_final,
                    )
                    db.add(ticket)
                    db.flush()
                    event(db,"SYSTEM","TICKET_CREATED","ticket",ticket.id,{"status":"OPEN","run_id":run.id,"initiator":run.created_by,"finding_id":db_finding.id})

            run.status = "COMPLETED"
            run.current_stage = "completed"
            run.progress_pct = 100
            run.completed_at = utcnow()
            event(db,run.created_by,"PIPELINE_COMPLETED","pipeline",run.id,{"status":run.status},{"status":"RUNNING"})
            db.commit()
        except Exception as exc:
            stage="processing"
            db.rollback()
            run = db.query(PipelineRun).filter(PipelineRun.id == run_id).first()
            if run:
                stage=run.current_stage or stage
                run.status = "FAILED"
                run.current_stage = "failed"
                run.error_message = "Pipeline failed at "+stage+" ("+type(exc).__name__+")"
                event(db,run.created_by,"PIPELINE_FAILED","pipeline",run.id,{"status":"FAILED"},{"status":"RUNNING"})
                run.completed_at = utcnow()
                db.commit()
        finally:
            db.close()

    def start(self, dataset_mode: str, integration_mode: str, start: datetime, end: datetime, seed: int, created_by: str | None) -> str:
        start,end=start.astimezone(timezone.utc),end.astimezone(timezone.utc)
        if not created_by: raise ValueError("Actor required")
        if dataset_mode!="simulated" or settings.dataset_mode!="simulated" or settings.integration_mode!="mock" or integration_mode != "mock":
            raise RuntimeError("INTEGRATION_MODE=integrated is unavailable: no configured external adapter modules")
        if not lock.acquire(blocking=False):
            raise HTTPException(409,"Pipeline busy")
        db = SessionLocal()
        try:
            dataset_ref = f"{dataset_mode}:{start.isoformat()}:{end.isoformat()}:{seed}"
            run_id = str(uuid.uuid4())
            if created_by=="SYSTEM": correlation.set(run_id)
            run = PipelineRun(
                id=run_id, dataset_mode=dataset_mode, integration_mode=integration_mode,
                dataset_version="demo-1.0", dataset_hash=hashlib.sha256(dataset_ref.encode()).hexdigest(),
                schema_version="1.1", module_versions={"seed":str(seed),"data": "mock-1.0", "simulator": "mock-1.0", "physics": "mock-1.0", "ai": "mock-1.0"},
                analysis_start=start, analysis_end=end, status="PENDING", current_stage="queued",
                progress_pct=0, started_at=utcnow(), completed_at=None, created_by=created_by,
            )
            db.add(run)
            event(db,created_by,"PIPELINE_STARTED","pipeline",run.id,{"status":"PENDING"})
            db.commit()
            thread = threading.Thread(target=self._execute, args=(run_id,correlation.get() or run_id), daemon=True)
            try:
                thread.start()
            except Exception:
                run.status="FAILED"
                run.completed_at=utcnow()
                run.error_message="Worker unavailable"
                event(db,created_by,"PIPELINE_FAILED","pipeline",run.id,{"status":"FAILED"},{"status":"PENDING"})
                db.commit()
                raise HTTPException(503,"Worker unavailable")
            return run_id
        except Exception:
            lock.release()
            raise
        finally:
            db.close()

    def _execute(self, run_id: str,request_id:str) -> None:
        correlation.set(request_id)
        try:
            self.run(run_id)
        finally:
            lock.release()
