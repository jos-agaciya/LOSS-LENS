"""Energy reconciliation: technical vs commercial split with Monte Carlo intervals."""
import numpy as np
import pandas as pd
from .config import Config

def _technical(inp, rating, km, cfg, k):
    """k = (draws,3) multipliers. Returns technical loss kWh, shape (draws, months)."""
    h = cfg.hours_per_month
    x = inp / (rating * cfg.power_factor * h)
    return (cfg.no_load_frac * rating * h * k[:, [0]]
            + cfg.full_load_frac * rating * h * x**2 * k[:, [1]]
            + inp * cfg.lt_loss_per_km * km * x * k[:, [2]])

def _flag(lo, hi, cfg):
    if lo > cfg.commercial_threshold: return "COMMERCIAL_LOSS"
    if hi < cfg.commercial_threshold: return "MOSTLY_TECHNICAL"
    return "UNRESOLVED"

def _row(unit, comm, inp_total, tech, cfg):
    lo, mid, hi = np.percentile(comm, [10, 50, 90])
    return dict(unit=unit, input_kwh=inp_total, technical_kwh=float(np.median(tech)),
                commercial_p10=lo/inp_total, commercial_p50=mid/inp_total,
                commercial_p90=hi/inp_total, commercial_kwh=mid,
                flag=_flag(lo/inp_total, hi/inp_total, cfg))

def reconcile(data, cfg=Config()):
    rng = np.random.default_rng(cfg.seed)
    u, n = cfg.param_uncertainty, cfg.mc_draws
    billed = (data["readings"].merge(data["consumers"][["consumer_id","dt_id"]])
              .pivot_table(index="dt_id", columns="month", values="billed_kwh", aggfunc="sum"))
    months = data["feeder"].month.to_numpy()
    feeder = data["feeder"].input_kwh.to_numpy()
    rows, metered_in, loose_bill, loose = [], 0.0, 0.0, []
    for d in data["dts"].itertuples():
        b = billed.reindex([d.dt_id])[months].fillna(0).to_numpy()[0]
        if not d.metered:
            loose.append(d); loose_bill = loose_bill + b
            continue
        inp = (data["dt_readings"].query("dt_id == @d.dt_id")
               .set_index("month").input_kwh.reindex(months).to_numpy())
        if np.isnan(inp).any():
            raise ValueError(f"{d.dt_id} is marked metered but has missing months")
        k = rng.uniform(1-u, 1+u, (n, 3))
        tech = _technical(inp, d.rating_kva, d.lt_km, cfg, k).sum(1)
        err = rng.normal(0, cfg.meter_error/np.sqrt(len(months)), n) * inp.sum()
        rows.append(_row(d.dt_id, inp.sum()+err-b.sum()-tech, inp.sum(), tech, cfg))
        metered_in = metered_in + inp
    if loose:
        # Unmetered DTs cannot be separated by energy balance: report them as ONE pool.
        ht = cfg.ht_loss_frac * rng.uniform(1-u, 1+u, n)
        pool = feeder / (1 + ht[:, None]) - metered_in
        err = rng.normal(0, cfg.meter_error/np.sqrt(len(months)), n) * feeder.sum()
        share = loose_bill
        tech = np.zeros(n)
        k = rng.uniform(1-u, 1+u, (n, 3))
        for d in loose:
            b = billed.reindex([d.dt_id])[months].fillna(0).to_numpy()[0]
            est_in = pool.mean(0) * b / np.maximum(share, 1)
            tech += _technical(est_in, d.rating_kva, d.lt_km, cfg, k).sum(1)
        comm = pool.sum(1) + err - share.sum() - tech
        rows.append(_row("UNMETERED_POOL", comm, float(np.median(pool.sum(1))), tech, cfg))
    return pd.DataFrame(rows)

def meter_next(data, balance):
    """Rank unmetered DTs: more billed energy and longer LT line = more resolved by a meter."""
    loose = data["dts"][~data["dts"].metered.astype(bool)]
    billed = (data["readings"].merge(data["consumers"][["consumer_id","dt_id"]])
              .groupby("dt_id").billed_kwh.sum())
    out = loose.assign(billed_kwh=loose.dt_id.map(billed).fillna(0))
    out["priority"] = out.billed_kwh * (1 + out.lt_km)
    return out.sort_values("priority", ascending=False)[["dt_id","billed_kwh","lt_km","priority"]]
