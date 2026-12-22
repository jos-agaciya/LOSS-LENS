from datetime import datetime,timezone,timedelta
import pytest
from app.config import Settings,settings
from app.integrations.factory import get_adapters
from app.integrations.validation import validate

@pytest.mark.parametrize("field",["negative","balance","width","unit","group","unresolved","theft","overlap","ranking","period","feeder","confidence"])
def test_invalid_module_output(field):
    data,sim,physics,ai=get_adapters()
    start,end="2025-01-01T00:00:00Z","2025-01-02T00:00:00Z"
    processed=data.process(sim.generate(42,start,end)["dataset_reference"],start,end)
    payload=ai.analyse(processed,physics.calculate(processed),42)
    validate(payload,start,end)
    t=payload["transformers"][0]
    if field=="negative": t["technical_loss_kwh"]=-1
    if field=="balance": t["conservative_excess_energy_kwh"]=55
    if field=="width": t["upper_bound_kwh"]=t["lower_bound_kwh"]=450
    if field=="unit": payload["findings"][0]["unit"]="MWh"
    if field=="group": payload["transformers"][16]["estimated_input_energy_kwh"]=390
    if field=="unresolved": payload["transformers"][-1]["lower_bound_kwh"]=0
    if field=="theft": payload["transformers"][-1]["cause_hypotheses"]=["SUSPECTED_NTL"]
    if field=="overlap": payload["findings"].append(dict(payload["findings"][0]))
    if field=="ranking": payload["feeders"][0].pop("ranking_basis")
    if field=="period": t["analysis_start"]=end
    if field=="feeder": payload["feeders"][0]["unresolved_energy_kwh"]=2000
    if field=="confidence": t["interval_confidence"]=1.2
    with pytest.raises(ValueError): validate(payload,start,end)

def test_integrated_disabled(monkeypatch):
    monkeypatch.setattr(settings,"integration_mode","integrated")
    with pytest.raises(RuntimeError,match="external adapter"): get_adapters()

@pytest.mark.parametrize("demo,key",[(True,"x"*40),(False,""),(False,"local-demo-only-change-for-production")])
def test_production(demo,key):
    with pytest.raises(RuntimeError):
        _=Settings(app_env="production",demo_mode=demo,jwt_secret_key=key).secret_key
