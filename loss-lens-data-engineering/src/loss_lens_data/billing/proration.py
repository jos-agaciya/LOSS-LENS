from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import json
from typing import Iterable

import pandas as pd


def prorate_billing(
    frame: pd.DataFrame,
    target_start: str | date,
    target_end: str | date,
    profile_path: str | Path | None = None,
    profile_method: str = "profile_then_uniform",
    unknown_profile_uncertainty: float = 0.20,
    profile_uncertainty: float = 0.10,
) -> pd.DataFrame:
    """Allocate billing energy to a target window while preserving row-level provenance."""
    window_start = pd.Timestamp(target_start).normalize()
    window_end = pd.Timestamp(target_end).normalize()
    profiles: dict[str, list[float]] = {}
    profile_source: str | None = None
    if profile_path:
        source = Path(profile_path)
        if source.exists():
            with source.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            profiles = payload.get("profiles", payload)
            profile_source = str(source)

    records: list[dict] = []
    for position, row in frame.iterrows():
        original = row.get("billed_kwh")
        start = pd.Timestamp(row["billing_start"]).normalize() if pd.notna(row.get("billing_start")) else pd.NaT
        end = pd.Timestamp(row["billing_end"]).normalize() if pd.notna(row.get("billing_end")) else pd.NaT
        prorated = 0.0
        method = "no_overlap"
        uncertainty = 0.0
        overlap_days = 0
        assumption = "No overlap with target window."

        if pd.isna(original) or start is pd.NaT or end is pd.NaT or end < start:
            method = "invalid_or_missing_period"
            uncertainty = 1.0
            assumption = "Missing, invalid, or non-numeric billing period; no energy is allocated."
        else:
            original = float(original)
            overlap_start = max(start, window_start)
            overlap_end = min(end, window_end)
            overlap_days = max(0, (overlap_end - overlap_start).days + 1)
            billing_days = (end - start).days + 1
            if overlap_days > 0:
                consumer_class = str(row.get("consumer_class", "unknown")).lower()
                profile = profiles.get(consumer_class)
                catch_up = bool(row.get("is_catch_up_bill", False))
                catch_up_flag = str(row.get("catch_up_quality_flag", ""))
                if catch_up and "ambiguous" in catch_up_flag:
                    prorated = 0.0
                    method = "catch_up_ambiguous_coverage"
                    uncertainty = 1.0
                    assumption = "Catch-up coverage is ambiguous; no energy is allocated until manual coverage confirmation."
                else:
                    can_profile = (
                    profile_method in {"profile_then_uniform", "profile"}
                    and profile is not None
                    and len(profile) == 7
                    and sum(float(value) for value in profile) > 0
                    )
                    if catch_up:
                        prorated = original * (overlap_days / billing_days)
                        method = "catch_up_uniform_across_declared_period"
                        uncertainty = float(row.get("catch_up_uncertainty", 0.25))
                        assumption = "Catch-up energy is distributed uniformly across its declared period, not added again."
                    elif can_profile:
                        daily_weight = 0.0
                        current = overlap_start
                        while current <= overlap_end:
                            daily_weight += float(profile[current.dayofweek])
                            current += timedelta(days=1)
                        full_weight = 0.0
                        current = start
                        while current <= end:
                            full_weight += float(profile[current.dayofweek])
                            current += timedelta(days=1)
                        prorated = original * (daily_weight / full_weight) if full_weight else 0.0
                        method = "weekday_profile"
                        uncertainty = float(profile_uncertainty)
                        assumption = f"Allocation uses profile for consumer class '{consumer_class}'."
                    else:
                        prorated = original * (overlap_days / billing_days)
                        method = "uniform_daily"
                        uncertainty = float(unknown_profile_uncertainty)
                        assumption = "Suitable profile unavailable; uniform daily allocation is documented fallback."

        record = row.to_dict()
        record.update({
            "original_billed_kwh": float(original) if pd.notna(original) else None,
            "prorated_kwh": float(prorated),
            "proration_method": method,
            "profile_source": profile_source if method == "weekday_profile" else None,
            "target_window_start": window_start.date().isoformat(),
            "target_window_end": window_end.date().isoformat(),
            "overlap_days": int(overlap_days),
            "billing_days": int((end - start).days + 1) if pd.notna(start) and pd.notna(end) and end >= start else 0,
            "proration_uncertainty": float(uncertainty),
            "proration_assumption": assumption,
            "proration_quality_flag": "ok" if method in {"weekday_profile", "uniform_daily", "catch_up_uniform_across_declared_period"} else "needs_manual_review",
            "source_dataset": str(row.get("source_dataset", "not_supplied")),
            "source_type": str(row.get("source_type", "real")),
            "original_record_present": True,
            "transformed_value_type": "prorated",
            "pipeline_origin": "loss_lens_data.billing.proration",
        })
        records.append(record)
    return pd.DataFrame(records)


def prorate_across_complete_windows(
    frame: pd.DataFrame,
    windows: Iterable[tuple[str | date, str | date]],
) -> pd.DataFrame:
    allocations = []
    normalized_windows = [(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize()) for start, end in windows]
    for index, (start, end) in enumerate(normalized_windows):
        if end < start:
            raise ValueError(f"Invalid prorating window: {start.date()} to {end.date()}")
        for previous_start, previous_end in normalized_windows[:index]:
            if start <= previous_end and previous_start <= end:
                raise ValueError("Proration windows overlap and could double-count billed energy")
    for start, end in normalized_windows:
        allocations.append(prorate_billing(frame, start, end))
    if not allocations:
        return pd.DataFrame()
    return pd.concat(allocations, ignore_index=True)


def verify_energy_conservation(
    original: pd.DataFrame,
    allocations: pd.DataFrame,
    tolerance_kwh: float = 0.001,
) -> dict:
    original_totals = original.groupby("consumer_id", dropna=False)["billed_kwh"].sum(min_count=1)
    allocated_totals = allocations.groupby("consumer_id", dropna=False)["prorated_kwh"].sum(min_count=1)
    comparison = pd.concat([original_totals.rename("original"), allocated_totals.rename("allocated")], axis=1).fillna(0)
    comparison["difference_kwh"] = comparison["allocated"] - comparison["original"]
    comparison["conserved"] = comparison["difference_kwh"].abs() <= tolerance_kwh
    return {
        "tolerance_kwh": tolerance_kwh,
        "all_consumers_conserved": bool(comparison["conserved"].all()),
        "maximum_absolute_difference_kwh": float(comparison["difference_kwh"].abs().max()) if not comparison.empty else 0.0,
        "consumer_results": comparison.reset_index().to_dict("records"),
    }
