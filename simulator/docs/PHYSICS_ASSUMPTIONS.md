# Physics and simulation assumptions (Bala, module 2)

All parameters are generic and configurable. They are **not calibrated to Odisha** or any specific utility; do not claim they represent one.

## Technical loss: `technical_loss(dtr, window) -> (low, mid, high)` kWh
Range = central 90% of a 2000-draw Monte Carlo over parameter uncertainty (seeded from transformer id + window, so repeatable).

| Component | Formula | Uncertainty |
|---|---|---|
| No-load (core) | P0 x hours | known nameplate +/-8%; else class default (100 W x (kVA/25)^0.7) +/-30% |
| Load (copper) | Pcu_fl x (peak loading)^2 x loss_factor x hours | same; peak loading = avg kVA / load factor / rating |
| LT line | 3 I_peak^2 R x dist x imbalance x loss_factor x hours | known length +/-15%, R +/-10%; else class range |

- loss_factor = 0.3 LF + 0.7 LF^2 (Hoppe approximation), so losses are not computed from average load alone.
- `dist` (0.2-0.4) accounts for load spread along the LT line; `imbalance` (1.0-1.35) for phase imbalance/neutral current.
- Power factor and load factor are drawn from class ranges (urban/rural); never assumed known.
- Missing `energy_out_kwh` -> class mean loading x rating, with wide (sigma 0.4) uncertainty. With it, `energy_out_rel_unc` (default 10%) is propagated. Note this input is itself derived from billed energy, so errors in billing flow into the loss range.
- 11 kV (HT) line loss is *not* in `technical_loss`; the simulator applies a per-feeder fraction (1-3% default) and reports it in `truth_feeder_daily.ht_loss_kwh`.
- Class defaults sit inside the ranges the simulator draws hidden truth from, so intervals are expected to cover truth in Generator A; Generator B shows what happens under mild misspecification (observed coverage was ~88% vs 90% nominal on the default scenarios).

## Expected unmetered load: `expected_unmetered_energy(load, window, rainfall_mm)`
- Agri flat-rate: connected kW x assumed hours/day (default 4) x utilisation (0.5-0.9) x monthly season factor x rainfall factor, with a lognormal scale (sigma 0.25 with rainfall data, 0.40 without). Rain factor = 1 - k x min(1, 3-day rain / threshold), k 0.5-0.9, threshold 25-60 mm.
- Street lights: connected kW x dusk-to-dawn hours (11.5 +/- 1.0 h seasonal) x working fraction (0.85-1.0).
- Intervals are deliberately wide; they feed the *upper bound* subtracted in the excess-energy lower bound.

## Simulator
- Daily resolution; 60 burn-in days precede the output window so the first bills are complete.
- **A (bottom-up):** per-consumer lognormal daily kWh with seasonal cosine, weekday effect for commercial/industry, feeder-wide AR(1) weather factor, i.i.d. noise. Agri pumps: kW x utilisation x hours x season x rainfall factor (per-feeder random k, threshold). Theft = step events: bypass (record 0-40% of true), tamper (30-70%), hooking (unrecorded kW, evening-weighted).
- **B (top-down):** transformer demand is a latent log-process (shared AR(1) feeder factor, random-phase seasonality, Student-t(4) shocks); Dirichlet consumer shares; agri on/off Markov regimes driven by rain; *progressive* (random-walk) theft; hooking as an AR(1) share of load; more bi-monthly billing and more estimated reads. Built to break Gaussian ratio assumptions.
- **Shared:** GIS errors (wrong link for the whole period, or physical move with late record update), meter faults (dead or 50-80% slow), billing (staggered cycle offsets, estimated / average / locked reads, catch-up bills that net out earlier estimates, flat agri bills), metered DTRs (0.5% noise, 1% missing days), feeder meter (0.2% noise).
- Hidden truth losses use the *same equations* as the estimator but with a single true parameter set per transformer; the estimator never sees those values (asset fields are blanked for ~40% of transformers and perturbed 5-8% for the rest).
- Catch-up bills: `kwh_billed` is the remainder after earlier estimated bills in the span, so bills are additive and total energy is conserved once a catch-up arrives. Periods still unresolved at the end of the data stay estimated.
