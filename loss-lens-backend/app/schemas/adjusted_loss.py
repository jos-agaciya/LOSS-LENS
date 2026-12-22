from pydantic import BaseModel


class AdjustedLossRead(BaseModel):
    feeder_id: str
    original_atc_loss_pct: float | None
    original_input_energy_kwh: float
    original_billed_energy_kwh: float
    original_collection_efficiency_pct: float | None
    identified_energy_gaps_kwh: float
    desk_energy_kwh: float
    engineering_energy_kwh: float
    registry_energy_kwh: float
    open_vigilance_energy_kwh: float
    energy_under_intervention_kwh: float
    blocked_energy_kwh: float
    unresolved_energy_kwh: float
    verified_gap_reduction_kwh: float
    remaining_unresolved_kwh: float
    tickets_by_status: dict[str, int]
    tickets_by_team: dict[str, int]
    warning: str | None = None
