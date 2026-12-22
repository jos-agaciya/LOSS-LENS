"""Pick inspections by expected net value under team capacity."""
from .config import Config

def plan(scores, capacity=50, per_dt_cap=10, cfg=Config()):
    s = scores.copy()
    # risk_score is a heuristic weight, not a calibrated probability
    s["expected_value_rs"] = (s.risk_score**3 * s.missing_kwh_month * cfg.recovery_months
                              * cfg.tariff_rs_per_kwh - cfg.visit_cost_rs).round(0)
    s = s[s.expected_value_rs > 0].sort_values("expected_value_rs", ascending=False)
    s = s.groupby("dt_id", sort=False).head(per_dt_cap).head(capacity)
    return s[["dt_id","risk_score","expected_value_rs","reason"]]
