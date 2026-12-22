from datetime import datetime
from typing import Literal
from pydantic import BaseModel, model_validator


class TransformerRead(BaseModel):
    dtr_id: str
    feeder_id: str
    dtr_name: str
    capacity_kva: float
    metering_status: str
    input_energy_source: Literal["MEASURED", "ESTIMATED", "GROUP_ESTIMATED", "UNAVAILABLE"]
    measured_input_energy_kwh: float | None = None
    estimated_input_energy_kwh: float | None = None
    lower_bound_kwh: float | None = None
    upper_bound_kwh: float | None = None
    interval_confidence: float | None = None
    billed_energy_kwh: float | None = None
    technical_loss_kwh: float | None = None
    legitimate_unmetered_energy_kwh: float | None = None
    proration_uncertainty_kwh: float | None = None
    conservative_excess_energy_kwh: float | None = None
    resolvability_status: Literal["RESOLVABLE", "GROUP_RESOLVABLE", "NOT_RESOLVABLE"]
    resolvability_reason: str
    group_id: str | None = None
    risk_score: float
    risk_level: str
    assigned_team: str
    cause_hypotheses: list[str] = []
    explanations: list[str] = []
    latitude: float | None = None
    longitude: float | None = None
    analysis_start: datetime
    analysis_end: datetime
    run_id: str

    @model_validator(mode="after")
    def validate_interval(self):
        import math
        for key,value in self.model_dump().items():
            if key.endswith("_kwh") and value is not None and (not math.isfinite(value) or value<0):
                raise ValueError("Invalid energy")
        lo,hi=self.lower_bound_kwh,self.upper_bound_kwh
        measured,estimated=self.measured_input_energy_kwh,self.estimated_input_energy_kwh
        if self.resolvability_status!="RESOLVABLE":
            group=self.resolvability_status=="GROUP_RESOLVABLE"
            if (group and not self.group_id) or self.input_energy_source!=("GROUP_ESTIMATED" if group else "UNAVAILABLE") or any(x is not None for x in (lo,hi,measured,estimated,self.interval_confidence,self.conservative_excess_energy_kwh)):
                raise ValueError("No individual estimates for unresolved or group assets")
        else:
            point=measured if measured is not None else estimated
            if (measured is not None and estimated is not None) or self.input_energy_source!=("MEASURED" if measured is not None else "ESTIMATED") or None in (lo,hi,point,self.interval_confidence) or not (lo<hi and lo<=point<=hi and 0<self.interval_confidence<=1):
                raise ValueError("Invalid uncertainty interval")
            if self.conservative_excess_energy_kwh is not None:
                amounts=[self.billed_energy_kwh,self.technical_loss_kwh,self.legitimate_unmetered_energy_kwh,self.proration_uncertainty_kwh if estimated is not None else (self.proration_uncertainty_kwh or 0)]
                if None in amounts or not math.isclose(self.conservative_excess_energy_kwh,max(0,lo-sum(amounts)),abs_tol=1e-8):
                    raise ValueError("Energy balance mismatch")
        if "SUSPECTED_NTL" in self.cause_hypotheses:
            raise ValueError("Independent evidence review required before publication")
        return self
