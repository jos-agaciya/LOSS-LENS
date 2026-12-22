"""Generator B: top-down and deliberately different from A (and from a Gaussian
input/billed-ratio model): transformer demand is a latent log-process with a
shared AR(1) feeder factor, random-phase seasonality and heavy-tailed (Student-t)
shocks; consumers get Dirichlet shares; agri pumps follow on/off regimes; theft
is progressive (random-walk) and hooking is a slowly varying share of load.
Use it to test misspecification of the estimator."""
from __future__ import annotations

import numpy as np

from .common import agg, event, members


def populate(d, rng):
    T, C, D, F = len(d.tf_ids), len(d.c_ids), d.D, len(d.f_ids)
    mu = d.tf_rating * 24 * 0.9 * np.where(d.tf_urban, 0.30, 0.22) * np.exp(rng.normal(0, 0.35, T))
    xf, x = np.empty((F, D)), np.zeros(F)
    for j in range(D):
        x = 0.92 * x + rng.normal(0, 0.08 * np.sqrt(1 - 0.92 ** 2), F)
        xf[:, j] = x
    amp, phase = rng.uniform(0.05, 0.35, (T, 1)), rng.uniform(0, 365, (T, 1))
    idio = rng.standard_t(4, (T, D)) * 0.05
    consumed = mu[:, None] * np.exp(xf[d.tf_feeder] + amp * np.cos(2 * np.pi * (d.doy[None, :] - phase) / 365.0) + idio)

    share = np.zeros(C)
    for t in range(T):
        idx = np.where(d.c_base_tf == t)[0]
        w = rng.dirichlet(np.ones(len(idx)) * 1.5)
        share[idx] = w * (~d.c_agri[idx])
    w = share[:, None] * rng.gamma(20, 1 / 20, (C, D))
    sumw = np.maximum(agg(w, d.phys, T), 1e-9)
    true = consumed[d.c_base_tf] * w / sumw[d.c_base_tf]

    ai = np.where(d.c_agri)[0]
    if len(ai):
        on, reg = np.ones(len(ai), bool), np.empty((len(ai), D))
        for j in range(D):
            p_off = np.where(d.rain[d.c_feeder[ai], j] > 10, 0.6, 0.12)
            r = rng.random(len(ai))
            on = np.where(on, r > p_off, r < 0.2)
            reg[:, j] = np.where(on, 1.0, 0.05)
        # pumps sit on top of the latent household/commercial demand (own on/off regime process)
        true[ai] = ((d.c_kw[ai] * rng.uniform(0.5, 0.9, len(ai)) * rng.uniform(4, 10, len(ai)))[:, None]
                    * reg * rng.gamma(10, 1 / 10, (len(ai), D)))
    d.true = true.astype(np.float32)
    inject_theft(d, rng)


def inject_theft(d, rng):
    ev, T, D = d.cfg["events"], len(d.tf_ids), d.D
    n_out = D - d.burn
    cons_t = agg(d.true.astype(float), d.phys, T)
    for t in rng.choice(T, size=int(round(ev["theft_tf_rate"] * T)), replace=False):
        mem = members(d, t)
        if len(mem) == 0:
            continue
        k = max(1, int(round(rng.uniform(*ev["theft_consumer_share"]) * len(mem))))
        for c in rng.choice(mem, size=min(k, len(mem)), replace=False):
            s = d.burn + int(rng.integers(0, int(0.6 * n_out)))
            if rng.random() < 0.4:
                m = rng.uniform(0.3, 0.7); d.theft_mult[c, s:] = m; kind = "theft_tamper"
            else:
                f = np.clip(rng.uniform(0.05, 0.3) + np.cumsum(rng.normal(0.002, 0.02, D - s)), 0, 0.9)
                d.theft_mult[c, s:] = 1 - f; m = float(f[-1]); kind = "theft_progressive_bypass"
            event(d, kind, "Vigilance", tf=int(t), cons=int(c), s=s, e=D, mag=float(m),
                  detail="recorded fraction (tamper) or final stolen fraction (progressive)")
        if rng.random() < ev["hooking_prob"]:
            s = d.burn + int(rng.integers(0, int(0.6 * n_out)))
            mu = rng.beta(2, 14)
            r, path = mu, np.empty(D - s)
            for j in range(D - s):
                r = mu + 0.97 * (r - mu) + rng.normal(0, 0.01)
                path[j] = max(r, 0.0)
            d.hooked[t, s:] = path * cons_t[t, s:]
            event(d, "theft_hooking", "Vigilance", tf=int(t), s=s, e=D, mag=float(mu),
                  detail="mean hooked share of consumed energy")
