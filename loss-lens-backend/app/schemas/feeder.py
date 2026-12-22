from datetime import datetime
from typing import Literal
from pydantic import BaseModel


class FeederRead(BaseModel):
    feeder_id: str
    feeder_name: str
    division: str
    subdivision: str
    analysis_start: datetime
    analysis_end: datetime
    input_energy_kwh: float
    billed_energy_kwh: float
    billing_efficiency_pct: float | None = None
    collection_efficiency_pct: float | None = None
    atc_loss_pct: float | None = None
    technical_loss_kwh: float
    legitimate_unmetered_energy_kwh: float
    unresolved_energy_kwh: float
    dtr_count: int
    metered_dtr_count: int
    dtr_metering_coverage_pct: float
    risk_level: str
    rank: int
    trend: str = "STABLE"
    data_quality_score: float
    run_id: str
    ranking_score: float|None=None
    ranking_basis: str|None=None
    ranking_factors: dict[str,float]|None=None
