from pathlib import Path
import pandas as pd
import math


def write_parquet(path: Path, rows: list[dict]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(path, index=False, engine="pyarrow")
    return {"file": path.name, "sha256": sha256_file(path), "rows": len(rows)}


def read_parquet(path: Path) -> list[dict]:
    if not path.exists():
        return []
    frame = pd.read_parquet(path, engine="pyarrow")
    frame = frame.where(pd.notnull(frame), None)
    records = frame.to_dict("records")
    def python_value(value):
        if isinstance(value, float) and math.isnan(value):
            return None
        if hasattr(value, "tolist"):
            value = value.tolist()
        if isinstance(value, dict):
            return {key: python_value(item) for key, item in value.items()}
        if isinstance(value, list):
            return [python_value(item) for item in value]
        if hasattr(value, "item"):
            try:
                converted = value.item()
                if isinstance(converted, float) and math.isnan(converted):
                    return None
                return python_value(converted)
            except ValueError:
                pass
        return value
    return [{key: python_value(value) for key, value in record.items()} for record in records]


def sha256_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
