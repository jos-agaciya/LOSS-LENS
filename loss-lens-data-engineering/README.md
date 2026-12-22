# LOSS-LENS Data Engineering and Data Quality Module

This repository implements the data engineering and quality layer for LOSS-LENS. It is a local, reproducible pipeline for masked utility data or clearly labelled synthetic data.

## What it implements

- CSV, Excel, Parquet, and JSON ingestion
- Canonical column adapters
- Dataset profiling and JSON/Markdown reports
- Uniform and weekday-profile billing proration
- Energy-conservation verification
- Bad-read, catch-up-bill, duplicate, and anomaly detection
- Historical topology lookup and inconsistency detection
- Residual-based mapping-suspect integration
- Feeder completeness, reliability, coverage, and certainty scores
- Provenance and uncertainty fields
- Partitioned Parquet outputs and run summaries
- Real/simulated source separation

## Workspace structure

```text
config/                  Pipeline and quality configuration
data/simulated/          Clearly labelled synthetic fixtures
data/raw/                Copied raw inputs
data/reports/            Profiles and feeder quality reports
data/processed/          Versioned run outputs
docs/                    Architecture and integration contracts
examples/                Example pipeline invocation
src/loss_lens_data/      Python package
tests/                   Automated tests
```

## Install

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Run

```powershell
python -m loss_lens_data.pipeline.runner --config config/pipeline.yaml
```

Or:

```powershell
python examples/run_pipeline.py
python -m pytest
```

## Synthetic-data limitation

The supplied fixtures are synthetic test data. They are not samples or measurements from Odisha utilities and must not be interpreted as real-world distribution conditions.

## Output

Each run creates a unique directory under `data/processed/<run-id>/` containing:

- `consumers/` partitioned Parquet
- `transformers/` Parquet
- `feeders/` Parquet
- `topology/` Parquet when topology is supplied
- `run_summary.json`
- `mapping_suspects.csv` when persistent residual warnings exist
- `topology_issues.csv` when topology issues exist

The pipeline also creates:

- `data/reports/dataset_profile.json`
- `data/reports/dataset_profile.md`
- `data/reports/feeder_quality_report.csv`
- `data/reports/feeder_quality_report.json`
- `data/reports/feeder_quality_report.md`
