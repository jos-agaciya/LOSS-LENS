from __future__ import annotations

import pandas as pd


def normalize_catch_up_bills(
    frame: pd.DataFrame,
    catch_up_types: tuple[str, ...] = ("catch-up", "catchup", "arrears", "back-bill"),
    catch_up_uncertainty: float = 0.25,
) -> pd.DataFrame:
    result = frame.copy()
    reading_types = result["reading_type"].fillna("").astype(str).str.lower()
    catch_up = reading_types.isin({value.lower() for value in catch_up_types})
    result["is_catch_up_bill"] = catch_up
    result["catch_up_normalization_method"] = "unknown_coverage"
    result["catch_up_uncertainty"] = pd.NA
    result["catch_up_quality_flag"] = ""

    for index, row in result[catch_up].iterrows():
        start = pd.to_datetime(row.get("billing_start"), errors="coerce")
        end = pd.to_datetime(row.get("billing_end"), errors="coerce")
        if pd.notna(start) and pd.notna(end) and end >= start:
            months = (end.year - start.year) * 12 + end.month - start.month + 1
            result.at[index, "catch_up_normalization_method"] = "uniform_across_declared_period"
            result.at[index, "catch_up_uncertainty"] = catch_up_uncertainty
            result.at[index, "catch_up_quality_flag"] = "allocated_without_additional_consumption" if months > 1 else "declared_period_is_single_month"
        else:
            result.at[index, "catch_up_quality_flag"] = "ambiguous_coverage_manual_review"
            result.at[index, "catch_up_uncertainty"] = 1.0

    result["catch_up_bill_excludes_original_charge"] = catch_up
    return result
