from __future__ import annotations

import pandas as pd


def prepare_topology(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if "consumer_id" not in result.columns:
        raise ValueError("Topology data requires consumer_id")
    for column in ("valid_from", "valid_to"):
        if column not in result.columns:
            raise ValueError(f"Topology data requires {column}")
        result[column] = pd.to_datetime(result[column], errors="coerce").dt.normalize()
    for column in ("transformer_id", "feeder_id"):
        if column not in result.columns:
            result[column] = pd.NA
    if "source_record" not in result.columns:
        result["source_record"] = "not_supplied"
    if "mapping_confidence" not in result.columns:
        result["mapping_confidence"] = pd.NA
    return result


def find_topology_issues(topology: pd.DataFrame) -> pd.DataFrame:
    issues: list[dict] = []
    for consumer_id, group in topology.groupby("consumer_id", dropna=False):
        normalized = group.sort_values("valid_from")
        if normalized["valid_from"].isna().any():
            issues.append({
                "consumer_id": consumer_id,
                "issue_type": "missing_validity_start",
                "detail": "One or more mapping records has no valid-from date",
                "recommended_action": "Supply the mapping start date",
            })
        invalid = normalized[
            normalized["valid_to"].notna()
            & (normalized["valid_to"] < normalized["valid_from"])
        ]
        if not invalid.empty:
            issues.append({
                "consumer_id": consumer_id,
                "issue_type": "invalid_validity_interval",
                "detail": "One or more mappings has valid-to earlier than valid-from",
                "recommended_action": "Correct or remove the invalid mapping",
            })
        overlapping = normalized.merge(
            normalized,
            on="consumer_id",
            suffixes=("_a", "_b"),
        )
        overlap_pairs = overlapping[
            (
                overlapping["valid_from_a"].notna()
                & overlapping["valid_from_b"].notna()
                & (overlapping["valid_from_a"] <= overlapping["valid_to_b"].fillna(pd.Timestamp.max))
                & (overlapping["valid_from_b"] <= overlapping["valid_to_a"].fillna(pd.Timestamp.max))
                & (overlapping["valid_from_a"] != overlapping["valid_from_b"])
            )
        ]
        if not overlap_pairs.empty:
            conflicting = overlap_pairs[
                (overlap_pairs["transformer_id_a"].astype(str) != overlap_pairs["transformer_id_b"].astype(str))
                | (overlap_pairs["feeder_id_a"].astype(str) != overlap_pairs["feeder_id_b"].astype(str))
            ]
            issues.append({
                "consumer_id": consumer_id,
                "issue_type": "contradictory_or_overlapping_validity",
                "detail": (
                    "More than one mapping is valid over a shared period"
                    if not conflicting.empty
                    else "Duplicate topology mappings overlap"
                ),
                "recommended_action": "Manual topology reconciliation",
            })
        if normalized["transformer_id"].isna().any() or normalized["feeder_id"].isna().any():
            issues.append({
                "consumer_id": consumer_id,
                "issue_type": "missing_mapping",
                "detail": "Transformer or feeder is missing in one or more mapping periods",
                "recommended_action": "Supply the missing entity mapping",
            })
    return pd.DataFrame(issues)
