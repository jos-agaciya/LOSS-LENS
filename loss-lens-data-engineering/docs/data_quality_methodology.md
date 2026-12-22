# Data-Quality Methodology

## Read quality

Bad-read checks preserve the original value and add booleans for estimated, average, locked, missing, duplicate, zero, negative, large-change, and spike conditions.

## Topology quality

Mappings are historical intervals. Missing, overlapping, or contradictory mappings are reported instead of overwritten.

## Mapping suspects

No suspect is raised from a single residual. The default threshold is three observations above 50 kWh over the configured residual integration period. These settings are configurable.

## Feeder score

The overall score is transparent and weighted:

```text
100 * (
  0.35 * completeness +
  0.25 * coverage +
  0.25 * reliable_reads +
  0.15 * certainty
)
```

Completeness, coverage, reliability, and certainty remain separate output metrics. The score is not a probability of theft.
