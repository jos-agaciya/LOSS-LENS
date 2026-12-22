from datetime import datetime
from pydantic import BaseModel


class FindingRead(BaseModel):
    finding_id: str
    run_id: str
    feeder_id: str
    dtr_id: str | None = None
    group_id: str | None = None
    cause_category: str
    description: str
    confidence: float
    energy_kwh: float
    conservative_energy_kwh: float
    assigned_team: str
    priority: int
    supporting_evidence: list[str] = []
    explanation: str = ""
    analysis_start: datetime
    analysis_end: datetime
    created_at: datetime
    is_mock: bool = True
    source_module: str = "mock-ai"
    unit: str|None=None
    observed: bool=False
    quality_valid: bool=False
    gap_lower_kwh: float|None=None
    gap_upper_kwh: float|None=None
    attribution_limit_kwh: float|None=None
    observation_id: str|None=None
