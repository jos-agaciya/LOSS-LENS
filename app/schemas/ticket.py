from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from app.core.enums import Team


class TicketCreate(BaseModel):
    feeder_id: str
    dtr_id: str | None = None
    group_id: str | None = None
    owner_team: Team
    finding_id: str | None = None
    priority: int = 3
    baseline_gap_kwh: float = Field(0,ge=0,allow_inf_nan=False)


class TicketUpdate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    version:int|None=None
    status: str | None = None
    assigned_user_id: str | None = None
    priority: int | None = None
    closure_reason: str | None = None


class TicketRead(BaseModel):
    id: str
    ticket_number: str
    stable_case_key: str
    feeder_id: str
    dtr_id: str | None
    group_id: str | None
    owner_team: str
    assigned_user_id: str | None
    status: str
    priority: int
    baseline_gap_kwh: float
    latest_gap_kwh: float | None
    attached_energy_kwh: float
    verified_gap_reduction_kwh: float
    created_at: datetime
    updated_at: datetime
    intervention_at: datetime | None
    closed_at: datetime | None
    closure_reason: str | None
    baseline_run_id: str | None
    verification_run_id: str | None
    version: int
