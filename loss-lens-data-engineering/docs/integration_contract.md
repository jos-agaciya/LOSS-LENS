# Team Integration Contract

## Bala: Grid Physics

Provide canonical records with `transformer_id`, `feeder_id`, `target_window_start/end`, `prorated_kwh`, `source_type`, asset fields, and `proration_uncertainty`.

## Nithesh: AI Engine

The AI engine should consume partitioned consumer Parquet files and the feeder-quality report. Residual observations must use:

- `entity_id`
- `entity_type`
- `observation_date`
- `residual_kwh`
- optional `suspected_mapping`

The residual interface generates data-quality mapping warnings only. It does not produce theft conclusions.

## Jos: Backend

Stable identifiers: `run_id`, `consumer_id`, `transformer_id`, and `feeder_id`. Machine-readable results are under `data/processed/<run-id>/` and `data/reports/`.

## Jagadesh: Frontend

Use `feeder_quality_report.json` for feeder summaries and each generated transformer/consumer record for uncertainty, topology, and quality flags.
