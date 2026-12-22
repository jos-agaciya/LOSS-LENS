from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from loss_lens_data.billing.bad_reads import detect_bad_reads
from loss_lens_data.billing.catchup import normalize_catch_up_bills
from loss_lens_data.billing.proration import prorate_billing, verify_energy_conservation
from loss_lens_data.ingestion.loaders import load_table
from loss_lens_data.ingestion.profiling import profile_dataset, write_profile
from loss_lens_data.mapping.detector import detect_mapping_suspects
from loss_lens_data.quality.reports import write_feeder_quality_reports
from loss_lens_data.quality.scoring import feeder_quality_metrics
from loss_lens_data.storage.parquet import create_run, write_partitioned_parquet
from loss_lens_data.topology.lookup import get_consumer_topology
from loss_lens_data.topology.versioning import find_topology_issues, prepare_topology
from loss_lens_data.validation.validators import normalize_schema, validate_canonical_records


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
LOGGER = logging.getLogger("loss_lens_data")


def load_yaml(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def run_pipeline(config_path: str | Path) -> dict[str, Any]:
    config_path = Path(config_path)
    config = load_yaml(config_path)
    project_root = Path(config.get("project_root")).resolve() if config.get("project_root") else config_path.resolve().parent.parent
    def resolve_project_path(value: str | None) -> Path | None:
        if not value:
            return None
        path = Path(value)
        return path.resolve() if path.is_absolute() else (project_root / path).resolve()
    schema = load_yaml(project_root / "config" / "schema.yaml")
    aliases = schema["canonical_columns"]
    quality_rules = load_yaml(project_root / "config" / "quality_rules.yaml")

    input_path = resolve_project_path(config["input"])
    if input_path is None:
        raise ValueError("Pipeline input is required")
    source_type = config["source_type"]
    if source_type not in {"real", "simulated"}:
        raise ValueError("source_type must be 'real' or 'simulated'")

    frame = load_table(input_path, config.get("format"))
    frame = normalize_schema(frame, aliases, source_type)
    frame["source_dataset"] = str(input_path)
    validation_errors = validate_canonical_records(frame)
    if validation_errors:
        raise ValueError("Canonical schema validation failed: " + "; ".join(validation_errors))
    profile = profile_dataset(frame, input_path.name, source_type)

    data_root = resolve_project_path(config["output"])
    if data_root is None:
        raise ValueError("Pipeline output is required")
    raw_dir = data_root / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_copy = raw_dir / input_path.name
    if input_path.resolve() != raw_copy.resolve():
        shutil.copy2(input_path, raw_copy)

    reports_dir = data_root / "reports"
    write_profile(profile, reports_dir)

    bad_read_config = quality_rules["bad_read"]
    frame = detect_bad_reads(
        frame,
        tuple(bad_read_config["estimated_reading_types"]),
        tuple(bad_read_config["average_reading_types"]),
        tuple(bad_read_config["locked_reading_types"]),
        bad_read_config["zero_consumption_threshold_kwh"],
        bad_read_config["large_change_factor"],
        bad_read_config["spike_z_threshold"],
        bad_read_config.get("inconsistent_duration_days"),
    )
    proration = config["proration"]
    frame = normalize_catch_up_bills(
        frame,
        catch_up_uncertainty=proration.get("catch_up_uncertainty", 0.25),
    )

    window = config["target_window"]
    profiles_path = resolve_project_path(config["profiles"]) if config.get("profiles") else None
    proration = config["proration"]
    prorated = prorate_billing(
        frame,
        window["start"],
        window["end"],
        profiles_path,
        proration["method"],
        proration["unknown_profile_uncertainty_kwh"],
        proration.get("profile_uncertainty", 0.10),
    )

    topology_issues = pd.DataFrame()
    topology_path = resolve_project_path(config["topology"]) if config.get("topology") else None
    topology = pd.DataFrame()
    if topology_path and topology_path.exists():
        topology = prepare_topology(load_table(topology_path, "csv"))
        topology_issues = find_topology_issues(topology)
        topology_lookups = []
        for row in prorated.to_dict("records"):
            consumer_id = str(row["consumer_id"])
            lookup = get_consumer_topology(topology, consumer_id, window["end"])
            topology_lookups.append(lookup)
        lookup_frame = pd.DataFrame(topology_lookups)
        lookup_frame = lookup_frame.rename(columns={
            "status": "topology_status",
            "reason": "topology_reason",
            "source_record": "topology_source_record",
        })
        lookup_frame = lookup_frame.drop(
            columns=[column for column in ("consumer_id", "reference_date", "transformer_id", "feeder_id") if column in lookup_frame.columns],
            errors="ignore",
        )
        prorated = pd.concat([prorated.reset_index(drop=True), lookup_frame.reset_index(drop=True)], axis=1)

    residuals = pd.DataFrame()
    residual_path = config.get("residuals")
    if residual_path:
        resolved_residual = resolve_project_path(residual_path)
        if resolved_residual is None:
            resolved_residual = project_root / residual_path
        if resolved_residual.exists():
            residuals = load_table(resolved_residual)
    mapping_config = quality_rules["mapping"]
    mapping_suspects = detect_mapping_suspects(
        residuals,
        mapping_config["minimum_observations"],
        mapping_config["residual_threshold_kwh"],
        mapping_config["rolling_window_days"],
    )

    quality = feeder_quality_metrics(prorated, topology_issues, mapping_suspects)
    quality_paths = write_feeder_quality_reports(quality, data_root / "reports")

    run_id, run_dir = create_run(
        data_root,
        source_type,
        config["pipeline_version"],
    )
    prorated["run_id"] = run_id
    prorated["pipeline_version"] = config["pipeline_version"]
    prorated["processing_timestamp"] = profile["generated_at"]
    prorated["data_value_type"] = "simulated" if source_type == "simulated" else "measured_or_reported"

    consumer_files = write_partitioned_parquet(
        prorated,
        run_dir / "consumers",
        ["source_type", "feeder_id"] if "feeder_id" in prorated else ["source_type"],
    )

    if "transformer_id" in prorated:
        transformer = prorated.groupby(
            ["source_type", "feeder_id", "transformer_id"], dropna=False,
            as_index=False,
        ).agg(
            prorated_billed_kwh=("prorated_kwh", "sum"),
            mean_proration_uncertainty=("proration_uncertainty", "mean"),
            consumer_count=("consumer_id", "nunique"),
        )
    else:
        transformer = pd.DataFrame()
    transformer_files = write_partitioned_parquet(
        transformer,
        run_dir / "transformers",
        ["source_type", "feeder_id"] if "feeder_id" in transformer else ["source_type"],
    )

    feeder = prorated.groupby(["source_type", "feeder_id"], dropna=False, as_index=False).agg(
        prorated_billed_kwh=("prorated_kwh", "sum"),
        consumer_count=("consumer_id", "nunique"),
        transformer_count=("transformer_id", "nunique") if "transformer_id" in prorated else ("consumer_id", "nunique"),
    )
    quality = quality.merge(
        feeder[["source_type", "feeder_id", "prorated_billed_kwh"]],
        left_on="feeder_id",
        right_on="feeder_id",
        how="left",
    )
    feeder_files = write_partitioned_parquet(
        quality,
        run_dir / "feeders",
        ["source_type"] if "source_type" in quality else None,
    )

    if not topology.empty:
        topology_files = write_partitioned_parquet(topology, run_dir / "topology", ["consumer_id"])
        topology_issues.to_csv(run_dir / "topology_issues.csv", index=False)
    else:
        topology_files = []
    if not mapping_suspects.empty:
        mapping_suspects.to_csv(run_dir / "mapping_suspects.csv", index=False)

    energy_conservation = verify_energy_conservation(
        frame,
        prorated,
        proration["conservation_tolerance_kwh"],
    )
    run_summary_path = run_dir / "run_summary.json"
    run_summary = json.loads(run_summary_path.read_text(encoding="utf-8"))
    run_summary.update({
        "input": str(input_path),
        "target_window": window,
        "energy_conservation": energy_conservation,
        "profile": profile,
        "quality_reports": {key: str(path) for key, path in quality_paths.items()},
        "outputs": {
            "consumers": [str(path) for path in consumer_files],
            "transformers": [str(path) for path in transformer_files],
            "feeders": [str(path) for path in feeder_files],
            "topology": [str(path) for path in topology_files],
        },
    })
    run_summary_path.write_text(json.dumps(run_summary, indent=2, default=str), encoding="utf-8")
    LOGGER.info("LOSS-LENS pipeline complete: run_id=%s source_type=%s", run_id, source_type)
    return run_summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="LOSS-LENS data engineering pipeline")
    parser.add_argument("--config", default="config/pipeline.yaml", help="Pipeline YAML config")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_pipeline(args.config)
        print(json.dumps({
            "run_id": result["run_id"],
            "source_type": result["source_type"],
            "energy_conservation": result["energy_conservation"]["all_consumers_conserved"],
        }, indent=2))
        return 0
    except Exception as exc:
        LOGGER.exception("Pipeline failed")
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
