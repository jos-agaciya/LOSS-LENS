"""Generator A: bottom-up. Each consumer has a seasonal, noisy daily profile;
transformers are sums of their consumers; theft/hooking are step events."""
from __future__ import annotations

import numpy as np

from . import physics as ph
from .common import event, members


def populate(d, rng):
    C, D, F = len(d.c_ids), d.D, len(d.f_ids)
    amp = np.where(d.tf_urban[d.c_base_tf], 0.25, 0.12)[:, None]
    season = 1 + amp * np.cos(2 * np.pi * (d.doy[None, :] - 140) / 365.0)
    biz = np.isin(d.c_kind, ["commercial", "industry"])[:, None]
    weekly = np.where(biz & (d.dow[None, :] >= 5), 0.7, 1.0)
    fc, x = np.empty((F, D)), np.zeros(F)
    for j in range(D):
        x = 0.8 * x + rng.normal(0, 0.04, F)
        fc[:, j] = np.exp(x)
    noise = np.exp(rng.normal(0, 0.18, (C, D)))
    true = np.nan_to_num(d.c_mean)[:, None] * season * weekly * fc[d.c_feeder] * noise

    ai = np.where(d.c_agri)[0]
    if len(ai):
        sf = np.array([ph.AGRI_SEASON[m] for m in d.month])
        rf = np.stack([ph.rain_factor(d.rain[f], k=rng.uniform(0.5, 0.9), th=rng.uniform(25, 60))
                       for f in range(F)])
        util, hrs = rng.uniform(0.6, 0.9, len(ai)), rng.uniform(4, 10, len(ai))
        true[ai] = ((d.c_kw[ai] * util * hrs)[:, None] * sf[None, :] * rf[d.c_feeder[ai]]
                    * np.exp(rng.normal(0, 0.2, (len(ai), D))))
    d.true = true.astype(np.float32)
    inject_theft(d, rng)


def inject_theft(d, rng):
    ev, T, D = d.cfg["events"], len(d.tf_ids), d.D
    n_out = D - d.burn
    for t in rng.choice(T, size=int(round(ev["theft_tf_rate"] * T)), replace=False):
        mem = members(d, t)
        if len(mem) == 0:
            continue
        k = max(1, int(round(rng.uniform(*ev["theft_consumer_share"]) * len(mem))))
        for c in rng.choice(mem, size=min(k, len(mem)), replace=False):
            s = d.burn + int(rng.integers(0, int(0.6 * n_out)))
            e = D if rng.random() < 0.8 else min(D, s + int(rng.integers(60, 200)))
            if rng.random() < 0.5:
                f = rng.uniform(0.6, 1.0); m = 1 - f; kind = "theft_bypass"
            else:
                m = rng.uniform(0.3, 0.7); kind = "theft_tamper"
            d.theft_mult[c, s:e] = m
            event(d, kind, "Vigilance", tf=int(t), cons=int(c), s=s, e=e, mag=float(m),
                  detail="recorded fraction of true consumption")
        if rng.random() < ev["hooking_prob"]:
            s = d.burn + int(rng.integers(0, int(0.6 * n_out)))
            kw = d.tf_rating[t] * rng.uniform(*ev["hooking_kw_per_kva"])
            prof = (1 + 0.15 * np.cos(2 * np.pi * (d.doy[s:] - 355) / 365.0)) * np.exp(rng.normal(0, 0.1, D - s))
            d.hooked[t, s:] = kw * 24 * prof
            event(d, "theft_hooking", "Vigilance", tf=int(t), s=s, e=D, mag=float(kw),
                  detail="average hooked kW (no consumer record)")
