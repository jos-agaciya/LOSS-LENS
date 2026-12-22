from __future__ import annotations

import pandas as pd


def detect_bad_reads(
    frame: pd.DataFrame,
    estimated_types: tuple[str, ...] = ("estimated", "est.", "estimate"),
    average_types: tuple[str, ...] = ("average", "avg"),
    locked_types: tuple[str, ...] = ("locked", "lock"),
    zero_threshold: float = 0.001,
    large_change_factor: float = 5.0,
    spike_z_threshold: float = 3.0,
    inconsistent_duration_days: int | None = None,
) -> pd.DataFrame:
    result = frame.copy()
    reading = result["reading_type"].fillna("").astype(str).str.lower()
    result["flag_estimated_reading"] = reading.isin({value.lower() for value in estimated_types})
    result["flag_average_reading"] = reading.isin({value.lower() for value in average_types})
    result["flag_locked_reading"] = reading.isin({value.lower() for value in locked_types})
    result["flag_missing_reading"] = result["reading_type"].isna() | reading.eq("")
    result["flag_duplicate_reading"] = result.duplicated(
        subset=[column for column in ("consumer_id", "billing_start", "billing_end") if column in result.columns],
        keep=False,
    )

    billed = pd.to_numeric(result.get("billed_kwh"), errors="coerce")
    result["flag_zero_consumption"] = billed.notna() & billed.abs().le(zero_threshold)
    result["flag_negative_consumption"] = billed.notna() & billed.lt(0)

    flags = [
        "flag_estimated_reading",
        "flag_average_reading",
        "flag_locked_reading",
        "flag_missing_reading",
        "flag_duplicate_reading",
        "flag_zero_consumption",
        "flag_negative_consumption",
    ]
    if inconsistent_duration_days is not None and {"billing_start", "billing_end"}.issubset(result.columns):
        durations = (
            pd.to_datetime(result["billing_end"], errors="coerce")
            - pd.to_datetime(result["billing_start"], errors="coerce")
        ).dt.days.add(1)
        result["flag_inconsistent_billing_duration"] = durations.notna() & durations.lt(1)
        flags.append("flag_inconsistent_billing_duration")
    else:
        result["flag_inconsistent_billing_duration"] = False
    if "consumer_id" in result.columns and billed is not None:
        ordered = result.assign(_billed=billed).sort_values(["consumer_id", "billing_start"] if "billing_start" in result else ["consumer_id"])
        change = ordered.groupby("consumer_id")["_billed"].pct_change().abs()
        ordered["flag_large_consumption_change"] = (change > (large_change_factor - 1)).fillna(False)
        z_scores = ordered.groupby("consumer_id")["_billed"].transform(
            lambda values: (values - values.mean()) / values.std(ddof=0) if values.std(ddof=0) not in (0, float("nan")) else 0
        )
        ordered["flag_consumption_spike"] = z_scores.abs().gt(spike_z_threshold)
        result = ordered.drop(columns=["_billed"])
        flags.extend(["flag_large_consumption_change", "flag_consumption_spike"])
    else:
        result["flag_large_consumption_change"] = False
        result["flag_consumption_spike"] = False
        flags.extend(["flag_large_consumption_change", "flag_consumption_spike"])

    result["quality_flags"] = result[flags].apply(
        lambda row: ",".join(flag for flag in flags if bool(row[flag])) or "ok",
        axis=1,
    )
    result["bad_read_report"] = result["quality_flags"] != "ok"
    return result
