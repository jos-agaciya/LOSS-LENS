from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import pandas as pd


FIELD_ALIASES = {
    "feeder_id": ("feeder_id", "feeder"),
    "transformer_id": ("transformer_id", "dtr_id", "transformer"),
    "consumer_id": ("consumer_id", "customer_id"),
    "billing_start": ("billing_start", "period_start"),
    "billing_end": ("billing_end", "period_end"),
    "billed_kwh": ("billed_kwh", "billed_energy", "units"),
    "reading_type": ("reading_type", "read_type"),
    "meter_reading_date": ("meter_reading_date", "reading_date"),
}


def _find_column(frame: pd.DataFrame, names: tuple[str, ...]) -> str | None:
    for name in names:
        if name in frame.columns:
            return name
    return None


def profile_dataset(frame: pd.DataFrame, dataset_name: str, source_type: str = "real") -> dict:
    date_columns = [column for column in frame.columns if "date" in column.lower() or "period" in column.lower()]
    date_ranges = {}
    for column in date_columns:
        parsed = pd.to_datetime(frame[column], errors="coerce")
        if parsed.notna().any():
            date_ranges[column] = {
                "min": parsed.min().isoformat(),
                "max": parsed.max().isoformat(),
            }

    available_fields = {key: _find_column(frame, names) for key, names in FIELD_ALIASES.items()}
    missing_fields = {key: True for key, column in available_fields.items() if column is None}

    unique_entities = {}
    for key in ("feeder_id", "transformer_id", "consumer_id"):
        column = available_fields[key]
        if column:
            unique_entities[key] = int(frame[column].nunique(dropna=True))

    smart_meter_column = _find_column(frame, ("smart_meter_available", "smart_meter", "communicating_meter"))
    dtr_meter_column = _find_column(frame, ("dtr_metered", "transformer_metered", "metered"))
    ground_truth_column = _find_column(frame, ("ground_truth", "theft_label", "confirmed_theft"))

    conclusions = {
        "available": [key for key, column in available_fields.items() if column is not None],
        "missing": list(missing_fields),
        "billing_alignment_possible": bool(available_fields["billing_start"] and available_fields["billing_end"] and available_fields["billed_kwh"]),
        "topology_possible": bool(available_fields["consumer_id"] and available_fields["transformer_id"] and available_fields["feeder_id"]),
        "ground_truth_available": ground_truth_column is not None,
        "assumptions_required": [],
    }
    if not conclusions["billing_alignment_possible"]:
        conclusions["assumptions_required"].append("Uniform or unavailable proration until billing-period fields are supplied.")
    if not conclusions["topology_possible"]:
        conclusions["assumptions_required"].append("Historical topology cannot be resolved until entity and mapping fields are supplied.")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_name,
        "source_type": source_type,
        "dataset": {
            "rows": int(len(frame)),
            "columns": int(len(frame.columns)),
            "column_names": list(frame.columns),
            "dtypes": {column: str(dtype) for column, dtype in frame.dtypes.items()},
            "duplicate_rows": int(frame.duplicated().sum()),
            "missing_values": {column: int(value) for column, value in frame.isna().sum().items()},
            "unique_entity_counts": unique_entities,
        },
        "electricity_distribution": {
            "field_mapping": available_fields,
            "date_ranges": date_ranges,
            "smart_meter_available": smart_meter_column is not None,
            "smart_meter_coverage_percentage": (
                round(100 * pd.to_numeric(frame[smart_meter_column], errors="coerce").fillna(False).mean(), 2)
                if smart_meter_column and smart_meter_column in frame
                else None
            ),
            "dtr_metering_coverage": dtr_meter_column is not None,
            "dtr_metering_coverage_percentage": (
                round(100 * pd.to_numeric(frame[dtr_meter_column], errors="coerce").fillna(False).mean(), 2)
                if dtr_meter_column and dtr_meter_column in frame
                else None
            ),
            "ground_truth_available": ground_truth_column is not None,
        },
        "conclusions": conclusions,
    }


def write_profile(profile: dict, output_dir: str | Path) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "dataset_profile.json"
    md_path = directory / "dataset_profile.md"
    json_path.write_text(json.dumps(profile, indent=2), encoding="utf-8")

    dataset = profile["dataset"]
    distribution = profile["electricity_distribution"]
    conclusions = profile["conclusions"]
    lines = [
        f"# Dataset Profile: {profile['dataset_name']}",
        "",
        f"- Source type: **{profile['source_type']}**",
        f"- Rows: {dataset['rows']}",
        f"- Columns: {dataset['columns']}",
        f"- Duplicate rows: {dataset['duplicate_rows']}",
        "",
        "## Field Availability",
        "",
        "| Field | Detected column |",
        "|---|---|",
    ]
    for key, column in distribution["field_mapping"].items():
        lines.append(f"| {key} | {column or 'Unavailable'} |")
    lines.extend([
        "",
        "## Conclusions",
        "",
        f"- Available fields: {', '.join(conclusions['available']) or 'None'}",
        f"- Missing fields: {', '.join(conclusions['missing']) or 'None'}",
        f"- Billing alignment possible: {conclusions['billing_alignment_possible']}",
        f"- Topology resolution possible: {conclusions['topology_possible']}",
        f"- Ground-truth labels available: {conclusions['ground_truth_available']}",
        "",
        "## Explicit Assumptions",
        "",
    ])
    if conclusions["assumptions_required"]:
        lines.extend(f"- {item}" for item in conclusions["assumptions_required"])
    else:
        lines.append("- No special assumptions required by the field audit.")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path
