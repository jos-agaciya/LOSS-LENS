from __future__ import annotations

import pandas as pd


def detect_mapping_suspects(
    residual_frame: pd.DataFrame,
    minimum_observations: int = 3,
    residual_threshold_kwh: float = 50.0,
    rolling_window_days: int = 90,
) -> pd.DataFrame:
    """Convert persistent reconciliation residual observations into data-quality warnings.

    This function never accepts or creates theft labels. A consumer or transformer flag
    requires several observations above the configured residual threshold.
    """
    required = {"entity_id", "entity_type", "observation_date", "residual_kwh"}
    if residual_frame.empty:
        return pd.DataFrame(columns=[
            "suspected_entity", "suspected_mapping", "residual_trend",
            "observation_window", "evidence_score", "reason",
            "recommended_manual_verification", "mapping_warning",
        ])
    missing = required - set(residual_frame.columns)
    if missing:
        raise ValueError(f"Residual integration data missing fields: {sorted(missing)}")

    frame = residual_frame.copy()
    frame["observation_date"] = pd.to_datetime(frame["observation_date"], errors="coerce")
    frame["residual_kwh"] = pd.to_numeric(frame["residual_kwh"], errors="coerce")
    suspects = []
    for (entity_id, entity_type), group in frame.dropna(subset=["observation_date", "residual_kwh"]).groupby(
        ["entity_id", "entity_type"],
        dropna=False,
    ):
        group = group.sort_values("observation_date")
        recent_end = group["observation_date"].max()
        window_start = recent_end - pd.Timedelta(days=rolling_window_days)
        windowed = group[
            (group["observation_date"] >= window_start)
            & (group["observation_date"] <= recent_end)
        ]
        persistent = windowed[windowed["residual_kwh"].abs() >= residual_threshold_kwh]
        if len(persistent) < minimum_observations:
            continue
        mean_residual = float(persistent["residual_kwh"].mean())
        trend = "persistent_positive" if mean_residual > 0 else "persistent_negative"
        mapping_value = None
        for column in ("suspected_mapping", "transformer_id", "feeder_id"):
            if column in persistent.columns and persistent[column].dropna().any():
                mapping_value = persistent[column].dropna().astype(str).iloc[-1]
                break
        evidence_score = min(1.0, len(persistent) / (minimum_observations * 2))
        suspects.append({
            "suspected_entity": str(entity_id),
            "entity_type": str(entity_type),
            "suspected_mapping": mapping_value,
            "residual_trend": trend,
            "observation_window": (
                persistent["observation_date"].min().date().isoformat()
                + " to "
                + persistent["observation_date"].max().date().isoformat()
            ),
            "mean_absolute_residual_kwh": float(persistent["residual_kwh"].abs().mean()),
            "evidence_score": evidence_score,
            "reason": "Residual exceeds threshold consistently across configured observation count",
            "recommended_manual_verification": "Verify meter, billing, GIS, and topology records",
            "mapping_warning": "mapping suspicion only; not evidence of theft",
        })
    return pd.DataFrame(suspects)
