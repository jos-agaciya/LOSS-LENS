from __future__ import annotations

from datetime import date
import pandas as pd


def get_consumer_topology(topology: pd.DataFrame, consumer_id: str, reference_date: str | date) -> dict:
    target = pd.Timestamp(reference_date).normalize()
    candidates = topology[
        (topology["consumer_id"].astype(str) == str(consumer_id))
        & topology["valid_from"].notna()
        & (topology["valid_from"] <= target)
        & (
            topology["valid_to"].isna()
            | (topology["valid_to"] >= target)
        )
    ]
    if candidates.empty:
        return {
            "consumer_id": consumer_id,
            "reference_date": target.date().isoformat(),
            "status": "unresolved",
            "reason": "No mapping valid on this date",
            "transformer_id": None,
            "feeder_id": None,
            "mapping_confidence": None,
        }
    if len(candidates) > 1:
        return {
            "consumer_id": consumer_id,
            "reference_date": target.date().isoformat(),
            "status": "contradictory",
            "reason": "Multiple mappings valid on this date",
            "candidate_count": int(len(candidates)),
            "transformer_ids": sorted(candidates["transformer_id"].dropna().astype(str).unique().tolist()),
            "feeder_ids": sorted(candidates["feeder_id"].dropna().astype(str).unique().tolist()),
        }
    mapping = candidates.iloc[0]
    return {
        "consumer_id": consumer_id,
        "reference_date": target.date().isoformat(),
        "status": "resolved",
        "reason": "One mapping valid on this date",
        "transformer_id": None if pd.isna(mapping["transformer_id"]) else str(mapping["transformer_id"]),
        "feeder_id": None if pd.isna(mapping["feeder_id"]) else str(mapping["feeder_id"]),
        "mapping_confidence": None if pd.isna(mapping["mapping_confidence"]) else float(mapping["mapping_confidence"]),
        "source_record": str(mapping["source_record"]),
    }
