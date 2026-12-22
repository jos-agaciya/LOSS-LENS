# gridsim - Bala (module 2): grid physics + synthetic simulator

```bash
pip install -e .[dev]
python -m gridsim generate configs/scenario_a_default.yaml --out out      # generator A
python -m gridsim generate configs/scenario_b_default.yaml --out out      # generator B (misspecification)
python -m gridsim sweep configs/scenario_a_default.yaml --shares 0.03 0.10 0.20 0.30 --seeds 1 2 3
pytest
```

```python
from gridsim import DTR, technical_loss, UnmeteredLoad, expected_unmetered_energy
low, mid, high = technical_loss(DTR("T0001", 63, "rural", energy_out_kwh=9000), ("2025-06-01", "2025-08-29"))
```

## Output per scenario (`out/<name>/`, Parquet, same schema for A and B)
`consumers`, `transformers` (asset fields NaN when missing), `feeders`, `topology` (recorded consumer->transformer intervals),
`bills` (read_type: actual / estimated / average / locked / catchup / flat), `dtr_readings` (metered DTRs only),
`feeder_input`, `weather`, `meta.json`.
`truth/`: `truth_transformer_daily` (true input, 3 loss components, consumed, hooked, theft, meter-fault, agri true vs flat-billed, mapping effect),
`truth_feeder_daily` (incl. HT loss), `truth_events` (cause, owner_team Desk/Engineering/Registry/Vigilance, magnitude), `truth_topology_physical`.

Truth identities: `true_input = consumed_true + hooked + tl_noload + tl_load + tl_lt`; `consumed_true = metered_recorded_phys + theft + meter_fault + agri_true`.
Fixed seeds live in the YAML configs; same seed -> identical files. Physics assumptions: `docs/PHYSICS_ASSUMPTIONS.md`.
