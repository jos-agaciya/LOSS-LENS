# Architecture

```text
Raw CSV / Excel / Parquet / JSON
              |
              v
Schema Adapter + Source Separation
              |
              v
Profiling + Canonical Validation
              |
              v
Bad Reads + Catch-up Normalization
              |
              v
Billing Proration
              |
              v
Topology Lookup + Residual Mapping Interface
              |
              v
Feeder Quality + Uncertainty
              |
              v
Parquet Outputs + Reports + Run Summary
```

The original input is never changed. Each run copies it to `data/raw/` and creates an isolated processed run directory.
