from __future__ import annotations

import pandas as pd


def feeder_quality_metrics(
    records: pd.DataFrame,
    topology_issues: pd.DataFrame | None = None,
    mapping_suspects: pd.DataFrame | None = None,
) -> pd.DataFrame:
    if "feeder_id" not in records.columns:
        records = records.copy()
        records["feeder_id"] = "UNKNOWN"

    topology_issues = topology_issues if topology_issues is not None else pd.DataFrame()
    mapping_suspects = mapping_suspects if mapping_suspects is not None else pd.DataFrame()
    rows = []
    for feeder_id, group in records.groupby("feeder_id", dropna=False):
        feeder_label = "UNKNOWN" if pd.isna(feeder_id) else str(feeder_id)
        total_consumers = int(group["consumer_id"].nunique(dropna=True)) if "consumer_id" in group else 0
        transformer_column = "transformer_id" if "transformer_id" in group else None
        total_transformers = int(group[transformer_column].nunique(dropna=True)) if transformer_column else 0

        if "consumer_id" in group and "transformer_id" in group:
            valid_mappings = group["transformer_id"].notna().sum()
            mapping_completeness = float(valid_mappings / len(group)) if len(group) else 0.0
        else:
            mapping_completeness = 0.0

        def percentage(flag: str) -> float:
            if flag not in group:
                return 0.0
            return float(group[flag].fillna(False).mean())

        catch_up_count = int(group["is_catch_up_bill"].fillna(False).sum()) if "is_catch_up_bill" in group else 0
        missing_billing = int(
            group[["billing_start", "billing_end", "billed_kwh"]].isna().any(axis=1).sum()
            if set(("billing_start", "billing_end", "billed_kwh")).issubset(group.columns)
            else 0
        )

        smart_coverage = 0.0
        if "smart_meter_available" in group:
            smart_coverage = float(group["smart_meter_available"].fillna(False).mean())
        dtr_coverage = 0.0
        if "dtr_metered" in group:
            dtr_coverage = float(group["dtr_metered"].fillna(False).mean())

        uncertainty = float(group["proration_uncertainty"].mean()) if "proration_uncertainty" in group else 1.0
        quality_flags = group["quality_flags"].fillna("ok") if "quality_flags" in group else pd.Series(["ok"])
        reliable_reads = quality_flags.eq("ok").mean()

        completeness = 1.0 - float(group.isna().mean().mean()) if len(group.columns) else 0.0
        coverage = (smart_coverage + dtr_coverage + mapping_completeness) / 3.0
        reliability = float(reliable_reads)
        certainty = 1.0 - min(max(uncertainty, 0.0), 1.0)
        overall = 100.0 * (0.35 * completeness + 0.25 * coverage + 0.25 * reliability + 0.15 * certainty)

        topology_count = 0
        if not topology_issues.empty and "feeder_id" in topology_issues:
            topology_count = int(topology_issues["feeder_id"].astype(str).eq(feeder_label).sum())
        mapping_count = 0
        if not mapping_suspects.empty:
            mapping_count = int(
                mapping_suspects["suspected_mapping"].astype(str).str.contains(feeder_label, na=False).sum()
                if "suspected_mapping" in mapping_suspects
                else 0
            )

        rows.append({
            "feeder_id": feeder_label,
            "total_consumers": total_consumers,
            "total_transformers": total_transformers,
            "valid_mapping_percentage": round(100.0 * mapping_completeness, 2),
            "estimated_reading_percentage": round(100.0 * percentage("flag_estimated_reading"), 2),
            "average_reading_percentage": round(100.0 * percentage("flag_average_reading"), 2),
            "locked_reading_percentage": round(100.0 * percentage("flag_locked_reading"), 2),
            "catch_up_bill_count": catch_up_count,
            "missing_billing_period_count": missing_billing,
            "smart_meter_coverage_percentage": round(100.0 * smart_coverage, 2),
            "dtr_metering_coverage_percentage": round(100.0 * dtr_coverage, 2),
            "mapping_suspect_count": mapping_count,
            "topology_inconsistency_count": topology_count,
            "mean_proration_uncertainty": round(uncertainty, 4),
            "completeness_score": round(completeness, 4),
            "reliability_score": round(reliability, 4),
            "coverage_score": round(coverage, 4),
            "certainty_score": round(certainty, 4),
            "overall_data_quality_score": round(overall, 2),
            "quality_score_method": "100*(0.35 completeness + 0.25 coverage + 0.25 reliable_reads + 0.15 certainty)",
        })
    return pd.DataFrame(rows)
