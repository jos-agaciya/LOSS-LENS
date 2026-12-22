import math
from app.schemas.feeder import FeederRead
from app.schemas.transformer import TransformerRead
from app.schemas.finding import FindingRead
from app.schemas.inspection import InspectionRead
from app.schemas.data_quality import DataQualityRead
from app.schemas.meter_next import MeterNextRead
from app.schemas.evaluation import EvaluationRead
from app.core.enums import Team

def validate(payload,start,end):
    evaluation=EvaluationRead(**payload["evaluation"])
    if not evaluation.is_mock or evaluation.metric_units.get("energy")!="kWh" or payload.get("is_mock") is not True:
        raise ValueError("Inconsistent provenance or units")
    models=dict(feeders=FeederRead,transformers=TransformerRead,findings=FindingRead,inspections=InspectionRead,meter_next=MeterNextRead,data_quality=DataQualityRead)
    for key,model in models.items():
        for r in payload[key]:
            model.model_validate(r)
            if key in ("feeders","transformers","findings") and (r["analysis_start"],r["analysis_end"])!=(start,end):
                raise ValueError("Analysis period mismatch")
            for k,v in r.items():
                if k.endswith("_kwh") and v is not None and (not math.isfinite(v) or v<0):
                    raise ValueError("Invalid kWh")
    feeder_ids={r["feeder_id"] for r in payload["feeders"]}
    assets={a["dtr_id"]:a["feeder_id"] for a in payload["transformers"]}
    if not feeder_ids or len(feeder_ids)!=len(payload["feeders"]) or len(assets)!=len(payload["transformers"]) or not set(assets.values())<=feeder_ids:
        raise ValueError("Missing or duplicate asset identity")
    for f in payload["feeders"]:
        if not f.get("ranking_basis") or not f.get("ranking_factors") or not math.isfinite(f["ranking_score"]) or not math.isclose(f["unresolved_energy_kwh"],max(0,f["input_energy_kwh"]-f["billed_energy_kwh"]-f["technical_loss_kwh"]-f["legitimate_unmetered_energy_kwh"])):
            raise ValueError("Invalid balance or ranking")
    for f in payload["findings"]:
        Team(f["assigned_team"])
        if f.get("unit")!="kWh" or not f["is_mock"] or f["cause_category"]=="SUSPECTED_NTL" or not 0<=f["confidence"]<=1 or f["conservative_energy_kwh"]>f["energy_kwh"]:
            raise ValueError("Unsupported finding")

    # A reconciliation may cover a group or its members, never both.
    groups={}
    for a in payload["transformers"]:
        if a.get("group_id"):
            groups.setdefault(a["group_id"],set()).add(a["dtr_id"])
    used=set()
    for row in payload["findings"]:
        if row.get("observed"):
            lo,hi=row.get("gap_lower_kwh"),row.get("gap_upper_kwh")
            if None in (lo,hi) or not lo<=row["conservative_energy_kwh"]<=hi or lo==hi or not row.get("observation_id"):
                raise ValueError("Invalid observation interval")
        group,dtr=row.get("group_id"),row.get("dtr_id")
        members=groups.get(group,set()) if group else {dtr}
        if any(assets.get(asset)!=row["feeder_id"] for asset in members):
            raise ValueError("Unrelated feeder or asset")
        if bool(group)==bool(dtr) or not members or used.intersection(members):
            raise ValueError("Ambiguous or overlapping attribution")
        used.update(members)
