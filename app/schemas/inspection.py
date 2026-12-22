from pydantic import BaseModel


class InspectionRead(BaseModel):
    rank: int
    finding_id: str
    feeder_id: str
    dtr_id: str | None = None
    conservative_recoverable_energy_kwh: float
    tariff_inr_per_kwh: float
    recovery_probability: float
    inspection_cost_inr: float
    expected_net_value_inr: float
    recommendation: str
    abstain_reason: str | None = None
    run_id: str
