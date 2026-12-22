# Adapter contracts

The Python protocols live in app/integrations/interfaces.py. The factory selects mock adapters only for simulated mock execution. Real data and integrated mode fail explicitly until registered. No teammate algorithms are installed. Version 1.1 publishes a separate immutable execution directory and records dataset_version, schema_version, module_versions and seed. Validate at the orchestration boundary before publishing. Raise errors on missing inputs or malformed outputs. A failed worker records the stage and exception class and cannot activate results.

| Owner | Method and inputs | Output dictionary |
|---|---|---|
| Bala | Simulator.generate with integer seed and UTC ISO start and end strings | dataset_reference string, optional ground_truth_reference string, seed, window and is_mock boolean |
| Swetha | DataEngineering.process with dataset_reference and UTC window strings | processed dataset reference, window, source_module, is_mock and quality metadata. Real integration must supply mapped Parquet, alignment, proration and provenance |
| Bala | Physics.calculate with processed dataset dictionary | feeders keyed by feeder_id with nonnegative technical_loss_kwh and legitimate_unmetered_kwh |
| Nithesh | AI.analyse with processed dictionary, physics dictionary and integer seed | feeders, transformers, findings, inspections, meter_next and data_quality row lists plus evaluation dictionary and provenance |
| Jagadesh | Versioned HTTP API with JWT | [API responses and role policy](api_contract.md) |

See app/schemas for field types. Identifiers are strings. Link feeder_id, dtr_id or group_id, finding_id and inspection finding references. The backend assigns run_id and persistent per-run finding IDs. Analysis windows must match. Mock quality rows currently come from MockAI. A real adapter must carry the data engineer's quality decisions through unchanged.

Use finite nonnegative kWh values, confidence in [0,1] and lower ? point ? upper with positive width. Individual conservative excess is max(0, lower input minus billed, technical, legitimate unmetered and applicable proration allowances). A measured mock has no estimated proration allowance. Group-only and unresolvable rows omit individual points, intervals and excess. DTR-017 retains the group identifier only. No synthetic group bounds are asserted. DTR-024 carries no theft hypothesis. SUSPECTED_NTL publication is blocked pending a reviewed independent-evidence contract. No consumer accusation is supported.

Mock feeder ranking uses descending input kWh, exposed as ranking_score with ranking_basis and ranking_factors. This explains the fixture order only. The actual ranking formula, group totals and uncertainty policy require owner confirmation. Mock finding allocations are illustrative case baselines distinct from physical excess. Never derive recovery from these allocations alone.

For recovery the proposed finding extension requires unit "kWh", observed and quality_valid booleans, unique observation_id string, conservative_energy_kwh, gap_lower_kwh, gap_upper_kwh and attribution_limit_kwh numbers. Use one unambiguous scope per finding and stable group membership. The live mock supplies no approved observations. The test-only adapter exercises these fields. Confirm the [conservative rules](api_contract.md) before enabling actual integrations.
