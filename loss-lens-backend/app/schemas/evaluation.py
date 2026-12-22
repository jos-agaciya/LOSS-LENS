from datetime import datetime
from pydantic import BaseModel


class EvaluationRead(BaseModel):
    transformer_input_mae_kwh: float | None = None
    transformer_input_rmse_kwh: float | None = None
    empirical_90_interval_coverage: float | None = None
    precision_at_k: dict[str, float] | None = None
    inspection_hit_rate: float | None = None
    meter_placement_gain: float | None = None
    error_vs_metering_coverage: list[dict] = []
    feeder_balance_baseline: dict | None = None
    proportional_allocation_baseline: dict | None = None
    random_inspection_baseline: dict | None = None
    sample_counts: dict = {}
    evaluation_dataset_id: str
    evaluation_period: dict
    metric_units: dict = {}
    ground_truth_available: bool
    is_mock: bool
    provenance: str
