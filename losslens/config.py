"""All engineering assumptions in one place. Replace with DISCOM values."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    seed: int = 7
    hours_per_month: float = 730.0
    # DT loss as a fraction of rating (ASSUMED; use nameplate/test data)
    no_load_frac: float = 0.0025
    full_load_frac: float = 0.0150
    power_factor: float = 0.90
    # LT line loss fraction at 100% DT loading per km (ASSUMED)
    lt_loss_per_km: float = 0.06
    ht_loss_frac: float = 0.030          # feeder HT line loss (ASSUMED)
    param_uncertainty: float = 0.30      # +/- on every technical parameter
    meter_error: float = 0.01            # 1% std on energy meters
    mc_draws: int = 1000
    commercial_threshold: float = 0.05   # commercial loss worth acting on
    tariff_rs_per_kwh: float = 5.5       # ASSUMED average tariff
    visit_cost_rs: float = 600.0         # ASSUMED cost per inspection
    recovery_months: float = 6.0
