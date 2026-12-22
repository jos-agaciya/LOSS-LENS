from __future__ import annotations

from pathlib import Path
import json
from datetime import datetime, timezone
import uuid
import pandas as pd


def write_partitioned_parquet(
    frame: pd.DataFrame,
    base_dir: str | Path,
    partition_columns: list[str] | None = None,
) -> list[Path]:
    base = Path(base_dir)
    base.mkdir(parents=True, exist_ok=True)
    if frame.empty:
        output = base / "data.parquet"
        frame.to_parquet(output, index=False)
        return [output]
    if partition_columns:
        existing = [column for column in partition_columns if column in frame.columns]
        if existing:
            frame.to_parquet(base, index=False, partition_cols=existing)
            return sorted(base.rglob("*.parquet"))
    output = base / "data.parquet"
    frame.to_parquet(output, index=False)
    return [output]


def create_run(
    output_root: str | Path,
    source_type: str,
    pipeline_version: str,
    run_id: str | None = None,
) -> tuple[str, Path]:
    resolved_run_id = run_id or f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = Path(output_root) / "processed" / resolved_run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "run_id": resolved_run_id,
        "source_type": source_type,
        "pipeline_version": pipeline_version,
        "processing_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    (run_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return resolved_run_id, run_dir
