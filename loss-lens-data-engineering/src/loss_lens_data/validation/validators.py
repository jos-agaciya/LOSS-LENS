from __future__ import annotations

import pandas as pd
from loss_lens_data.validation.schemas import CanonicalConsumerRecord


def validate_canonical_records(frame: pd.DataFrame) -> list[str]:
    """Validate canonical rows and return readable Pydantic-style errors."""
    errors: list[str] = []
    for index, row in frame.iterrows():
        payload = row.to_dict()
        payload = {key: (None if pd.isna(value) else value) for key, value in payload.items()}
        try:
            CanonicalConsumerRecord.model_validate(payload)
        except Exception as exc:
            errors.append(f"row {index}: {exc}")
    return errors


def normalize_schema(frame: pd.DataFrame, aliases: dict[str, list[str]], source_type: str) -> pd.DataFrame:
    result = frame.copy()
    for canonical, choices in aliases.items():
        if canonical not in result.columns:
            match = next((choice for choice in choices if choice in result.columns), None)
            if match:
                result[canonical] = result[match]
    required = ("consumer_id",)
    missing = [column for column in required if column not in result.columns]
    if missing:
        raise ValueError(f"Required canonical fields missing: {missing}")
    result["source_type"] = source_type
    for date_column in ("billing_start", "billing_end", "meter_reading_date"):
        if date_column in result.columns:
            result[date_column] = pd.to_datetime(result[date_column], errors="coerce").dt.normalize()
    if "billed_kwh" in result.columns:
        result["billed_kwh"] = pd.to_numeric(result["billed_kwh"], errors="coerce")
    if "reading_type" not in result.columns:
        result["reading_type"] = "normal"
    else:
        result["reading_type"] = result["reading_type"].fillna("normal").astype(str).str.lower()
    if "consumer_class" not in result.columns:
        result["consumer_class"] = "unknown"
    return result
