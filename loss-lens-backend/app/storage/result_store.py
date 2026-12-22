import json
from pathlib import Path
from app.storage.parquet_store import write_parquet, read_parquet
from app.storage.parquet_store import sha256_file


class ResultStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir

    def publish(self, run_id: str, payload: dict) -> dict:
        directory = self.data_dir / "runs" / run_id
        directory.mkdir(parents=True, exist_ok=False)
        manifest = {"run_id": run_id, "schema_version": "1.1", "files": {}}
        for key in ("feeders", "transformers", "findings", "inspections", "meter_next", "data_quality"):
            result = write_parquet(directory / f"{key}.parquet", payload[key])
            manifest["files"][key] = result
        evaluation_path = directory / "evaluation.json"
        evaluation_path.write_text(json.dumps(payload["evaluation"], indent=2), encoding="utf-8")
        manifest["files"]["evaluation"] = {"file": "evaluation.json", "sha256": sha256_file(evaluation_path), "schema_version": "1.0"}
        manifest_path = directory / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest

    def read(self, run_id: str, key: str):
        directory = self.data_dir / "runs" / run_id
        if key == "evaluation":
            path = directory / "evaluation.json"
            return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if key == "manifest":
            path = directory / "manifest.json"
            return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        rows=read_parquet(directory / f"{key}.parquet")
        if key=="transformers":
            from app.schemas.transformer import TransformerRead
            try:
                for row in rows: TransformerRead.model_validate(row)
            except ValueError:
                raise HTTPException(409,"Archived transformer data violates uncertainty or energy rules. Publish a validated run.")
        return rows

import hashlib
from fastapi import HTTPException
from app.config import settings

def digest(manifest):
    return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def verify(run):
    directory=settings.data_path/"runs"/run.id
    try:
        expected=dict(run.output_manifest)
        checksum=expected.pop("manifest_sha256")
        path=directory/"manifest.json"
        raw=expected.pop("manifest_file_sha256",None)
        if raw and (sha256_file(path)!=raw or digest(expected)!=checksum): raise ValueError()
        if not raw and run.schema_version!="1.0": raise ValueError()
        if json.loads(path.read_bytes())!=expected or expected["run_id"]!=run.id: raise ValueError()
        if set(expected["files"])!=set("feeders transformers findings inspections meter_next data_quality evaluation".split()): raise ValueError()
        for key,item in expected["files"].items():
            name=key+(".json" if key=="evaluation" else ".parquet")
            if item["file"]!=name or sha256_file(directory/name)!=item["sha256"]: raise ValueError()
    except (ValueError,TypeError,OSError,KeyError):
        raise HTTPException(409,"Published output integrity check failed")
