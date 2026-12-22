"""Synthetic feeder with injected theft, for testing only. NOT real data.
Includes honest confounders (vacant premises, rooftop solar) that look like theft."""
import numpy as np
import pandas as pd
from .config import Config

CATS = {"domestic": (2.0, 110), "commercial": (6.0, 450), "industrial": (25.0, 2600)}

def simulate(cfg=Config(), n_dt=20, per_dt=60, months=18, metered_share=0.6):
    rng = np.random.default_rng(cfg.seed)
    cons, reads, dts, dt_reads = [], [], [], []
    season = 1 + 0.18 * np.sin(2 * np.pi * (np.arange(months) - 1) / 12)
    metered = rng.permutation(n_dt) < int(n_dt * metered_share)
    theft_dt = rng.random(n_dt) < 0.4
    feeder = np.zeros(months)
    for d in range(n_dt):
        dt_id, billed, actual = f"DT{d:02d}", np.zeros(months), np.zeros(months)
        for i in range(per_dt):
            cid = f"{dt_id}-C{i:03d}"
            cat = rng.choice(list(CATS), p=[0.82, 0.15, 0.03])
            load, base = CATS[cat]
            size = rng.lognormal(0, 0.35)
            use = base * size * season * rng.lognormal(0, 0.10, months)
            bill, label = use.copy(), "normal"
            if rng.random() < (0.16 if theft_dt[d] else 0.02):
                label = "theft"
                start = rng.integers(0, months - 5)   # 0 = theft from day one
                bill[start:] *= rng.uniform(0.2, 0.65)
            elif rng.random() < 0.04:
                label = "vacant"
                start = rng.integers(3, months - 4)
                use[start:] *= 0.15; bill = use.copy()
            elif rng.random() < 0.03:
                label = "solar"
                start = rng.integers(3, months - 4)
                use[start:] *= 0.45; bill = use.copy()
            billed += bill; actual += use
            cons.append((cid, dt_id, cat, round(load * size, 2), label))
            reads += [(cid, m, bill[m]) for m in range(months)]
        rating = float(np.ceil(actual.mean() / (730 * 0.9 * 0.55) / 25) * 25)
        length = float(rng.uniform(0.4, 1.8))
        x = actual / (rating * cfg.power_factor * cfg.hours_per_month)
        tech = (cfg.no_load_frac * rating * 730 + cfg.full_load_frac * rating * 730 * x**2
                + actual * cfg.lt_loss_per_km * length * x) * rng.uniform(0.85, 1.15)
        inp = actual + tech
        feeder += inp
        dts.append((dt_id, rating, length, bool(metered[d])))
        if metered[d]:
            noisy = inp * rng.normal(1, cfg.meter_error, months)
            dt_reads += [(dt_id, m, noisy[m]) for m in range(months)]
    feeder *= (1 + cfg.ht_loss_frac) * rng.normal(1, cfg.meter_error, months)
    return dict(
        consumers=pd.DataFrame(cons, columns=["consumer_id","dt_id","category","sanctioned_kw","truth"]),
        readings=pd.DataFrame(reads, columns=["consumer_id","month","billed_kwh"]),
        dts=pd.DataFrame(dts, columns=["dt_id","rating_kva","lt_km","metered"]),
        dt_readings=pd.DataFrame(dt_reads, columns=["dt_id","month","input_kwh"]),
        feeder=pd.DataFrame({"month": range(months), "input_kwh": feeder}))
