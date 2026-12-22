from __future__ import annotations

from pathlib import Path
import json

import pandas as pd


def write_feeder_quality_reports(frame: pd.DataFrame, output_dir: str | Path) -> dict[str, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    csv_path = directory / "feeder_quality_report.csv"
    json_path = directory / "feeder_quality_report.json"
    md_path = directory / "feeder_quality_report.md"

    frame.to_csv(csv_path, index=False)
    json_path.write_text(json.dumps(frame.to_dict("records"), indent=2), encoding="utf-8")

    if frame.empty:
        markdown = "# Feeder Data Quality Report\n\nNo feeder records were available.\n"
    else:
        columns = list(frame.columns)
        header = "| " + " | ".join(columns) + " |"
        separator = "| " + " | ".join("---" for _ in columns) + " |"
        body = []
        for record in frame.to_dict("records"):
            body.append("| " + " | ".join(str(record[column]) for column in columns) + " |")
        markdown = "# Feeder Data Quality Report\n\n" + "\n".join([header, separator, *body])
    md_path.write_text(markdown, encoding="utf-8")
    return {"csv": csv_path, "json": json_path, "markdown": md_path}
