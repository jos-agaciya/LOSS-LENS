# Canonical Data Dictionary

| Field | Type | Units | Meaning | Required |
|---|---|---|---|---|
| consumer_id | string | - | Stable masked consumer identifier | Yes |
| transformer_id | string | - | Stable masked transformer identifier | No |
| feeder_id | string | - | Stable masked feeder identifier | No |
| billing_start | date | ISO date | Start of reported billing period | No |
| billing_end | date | ISO date | End of reported billing period | No |
| billed_kwh | float | kWh | Reported billed energy | No |
| prorated_kwh | float | kWh | Energy allocated to target window | Generated |
| proration_method | enum | - | weekday_profile, uniform_daily, or review flag | Generated |
| proration_uncertainty | float | proportion | 0.10 for profile, configurable fallback, 1.0 unresolved | Generated |
| reading_type | string | - | Normal, estimated, average, locked, catch-up, or utility-defined | No |
| consumer_class | string | - | Tariff/load class used for profile lookup | No |
| source_type | enum | - | real or simulated | Yes |
| data_value_type | enum | - | measured_or_reported or simulated | Generated |
| run_id | string | - | Unique pipeline execution identifier | Generated |
| pipeline_version | string | semver | Processing implementation version | Generated |
| topology_status | enum | - | resolved, unresolved, or contradictory | Generated |
| quality_flags | string list | comma-separated | Reading and mapping-quality warnings | Generated |
