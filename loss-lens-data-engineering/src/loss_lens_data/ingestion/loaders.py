from __future__ import annotations

from pathlib import Path
import json
import pandas as utility_pd


def load_table(path: str | Path, file_format: str | None = None) -> utility_pd.DataFrame:
    """Load CSV, Excel, Parquet, or JSON without modifying the source file."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"Input dataset not found: {source}")

    resolved_format = (file_format or source.suffix.lower().lstrip(".")).lower()
    if resolved_format == "csv":
        return utility_pd.read_csv(source)
    if resolved_format in {"xlsx", "xls", "excel"}:
        return utility_pd.read_excel(source)
    if resolved_format == "parquet":
        return utility_pd.read_parquet(source)
    if resolved_format in {"json", "jsonl", "ndjson"}:
        if resolved_format == "jsonl" or resolved_format == "ndjson":
            return utility_pd.read_json(source, lines=True)
        with source.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        if isinstance(payload, list):
            return utility_pd.DataFrame(payload)
        if isinstance(payload, dict):
            if "records" in payload and isinstance(payload["records"], list):
                return utility_pd.DataFrame(payload["records"])
            return utility_pd.json_normalize(payload)
        raise ValueError("JSON input must contain a record list or records object")
    raise ValueError(f"Unsupported input format: {resolved_format}")
