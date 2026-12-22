from pydantic import BaseModel


class MeterNextRead(BaseModel):
    rank: int
    dtr_id: str
    feeder_id: str
    current_uncertainty_width_kwh: float
    expected_uncertainty_reduction_kwh: float
    estimated_meter_cost_inr: float
    uncertainty_reduction_per_rupee: float
    rationale: str
    run_id: str
