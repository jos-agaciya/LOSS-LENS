"""Grid physics: technical-loss ranges and expected unmetered load.

All numbers here are GENERIC, CONFIGURABLE class defaults. They are not
calibrated to any specific utility or state (do not claim they represent Odisha).
Override any of them by editing CLASS_PARAMS / AGRI_SEASON or by passing known
asset values on the DTR object.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import pandas as pd

SQRT3 = 3 ** 0.5


class Range(NamedTuple):
    """(low, mid, high) in kWh. Unpacks like a plain tuple."""
    low: float
    mid: float
    high: float


# Uniform ranges used when an asset value is unknown. loading = default mean
# loading (average kVA / rating) used when no energy estimate is supplied.
CLASS_PARAMS = {
    "urban": dict(lt_km=(0.10, 0.35), r_ohm_km=(0.25, 0.50), load_factor=(0.35, 0.60),
                  pf=(0.88, 0.97), dist=(0.20, 0.40), imbalance=(1.0, 1.2), loading=0.20),
    "rural": dict(lt_km=(0.3, 1.0), r_ohm_km=(0.40, 0.90), load_factor=(0.20, 0.45),
                  pf=(0.80, 0.92), dist=(0.20, 0.40), imbalance=(1.05, 1.35), loading=0.15),
}

# Relative pump-running activity by calendar month (illustrative seasonal shape).
AGRI_SEASON = {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.9, 5: 0.8, 6: 0.6, 7: 0.4, 8: 0.4,
               9: 0.5, 10: 0.7, 11: 0.9, 12: 1.0}


def core_loss_default_w(kva: float) -> float:
    """Illustrative no-load (core) loss in W; power-law through ~100 W @ 25 kVA."""
    return 100.0 * (kva / 25.0) ** 0.7


def copper_loss_default_w(kva: float) -> float:
    """Illustrative full-load copper loss in W; ~600 W @ 25 kVA."""
    return 600.0 * (kva / 25.0) ** 0.75


@dataclass
class DTR:
    transformer_id: str
    rating_kva: float
    cls: str = "rural"                      # 'urban' | 'rural'
    energy_out_kwh: float | None = None     # estimated energy delivered in the window
    energy_out_rel_unc: float = 0.10        # 1-sigma log-uncertainty on that estimate
    core_loss_w: float | None = None        # None -> class default, wide range
    copper_loss_fl_w: float | None = None
    lt_length_km: float | None = None
    conductor_r_ohm_km: float | None = None
    voltage_kv: float = 0.415


def loss_components(e_out_kwh, hours, rating_kva, p0_w, pcu_fl_w, lt_km, r_ohm_km,
                    lf, pf, dist, imbalance, voltage_kv=0.415):
    """Deterministic loss (kWh) given parameters. Vectorised; used by both the
    estimator (with sampled params) and the simulator (with 'true' params).

    no-load   = P0 * hours
    load loss = Pcu_fl * (peak loading)^2 * loss_factor * hours
    LT line   = 3 I_peak^2 R * dist * imbalance * loss_factor * hours
    loss_factor = 0.3 LF + 0.7 LF^2   (Hoppe approximation)
    """
    e = np.asarray(e_out_kwh, dtype=float)
    avg_kva = e / hours / pf
    peak_kva = avg_kva / lf
    loading = peak_kva / rating_kva
    lossf = 0.3 * lf + 0.7 * lf ** 2
    noload = p0_w * hours / 1000.0 * np.ones_like(e)
    load = pcu_fl_w * loading ** 2 * lossf * hours / 1000.0
    i_peak = peak_kva / (SQRT3 * voltage_kv)
    lt = 3.0 * i_peak ** 2 * (r_ohm_km * lt_km) * dist * imbalance * lossf * hours / 1000.0
    return noload, load, lt


def sample_true_params(rng, cls: str, rating_kva: float) -> dict:
    """Draw one 'true' parameter set (used by the simulator as hidden truth)."""
    cp = CLASS_PARAMS[cls]
    return dict(
        p0_w=core_loss_default_w(rating_kva) * rng.uniform(0.8, 1.25),
        pcu_fl_w=copper_loss_default_w(rating_kva) * rng.uniform(0.8, 1.25),
        lt_km=rng.uniform(*cp["lt_km"]), r_ohm_km=rng.uniform(*cp["r_ohm_km"]),
        lf=rng.uniform(*cp["load_factor"]), pf=rng.uniform(*cp["pf"]),
        dist=rng.uniform(*cp["dist"]), imbalance=rng.uniform(*cp["imbalance"]),
    )


def _missing(x) -> bool:
    return x is None or (isinstance(x, float) and np.isnan(x))


def _draw(rng, n, known, rel, lo, hi):
    if not _missing(known):
        return known * rng.uniform(1 - rel, 1 + rel, n)
    return rng.uniform(lo, hi, n)


def _seed(*parts) -> int:
    return int(hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


def _hours(window) -> float:
    s, e = pd.Timestamp(window[0]), pd.Timestamp(window[1])
    return ((e - s).days + 1) * 24.0


def technical_loss(dtr: DTR, window, n_draws: int = 2000, interval: float = 0.90,
                   components: bool = False, seed: int | None = None):
    """technical_loss(dtr, window) -> (low, mid, high) kWh.

    window = (start, end) inclusive dates. The range is the central `interval`
    of a Monte-Carlo over parameter uncertainty: wide class-default ranges for
    missing asset data, narrow +/-8-15% for known nameplate values. Results are
    deterministic for a given (transformer_id, window).
    """
    hours = _hours(window)
    rng = np.random.default_rng(seed if seed is not None
                                else _seed(dtr.transformer_id, window[0], window[1]))
    cp = CLASS_PARAMS[dtr.cls]
    n = n_draws
    pf = rng.uniform(*cp["pf"], n)
    lf = rng.uniform(*cp["load_factor"], n)
    dist = rng.uniform(*cp["dist"], n)
    imb = rng.uniform(*cp["imbalance"], n)
    c0, cc = core_loss_default_w(dtr.rating_kva), copper_loss_default_w(dtr.rating_kva)
    p0 = _draw(rng, n, dtr.core_loss_w, 0.08, 0.7 * c0, 1.3 * c0)
    pcu = _draw(rng, n, dtr.copper_loss_fl_w, 0.08, 0.7 * cc, 1.3 * cc)
    lt_km = _draw(rng, n, dtr.lt_length_km, 0.15, *cp["lt_km"])
    r = _draw(rng, n, dtr.conductor_r_ohm_km, 0.10, *cp["r_ohm_km"])
    if _missing(dtr.energy_out_kwh):
        e = cp["loading"] * dtr.rating_kva * pf * hours * np.exp(rng.normal(0, 0.4, n))
    else:
        e = dtr.energy_out_kwh * np.exp(rng.normal(0, dtr.energy_out_rel_unc, n))
    nl, ld, lt = loss_components(e, hours, dtr.rating_kva, p0, pcu, lt_km, r, lf, pf,
                                 dist, imb, dtr.voltage_kv)
    q = [(1 - interval) / 2 * 100, 50, (1 + interval) / 2 * 100]

    def rng_of(x):
        return Range(*[float(v) for v in np.percentile(x, q)])

    total = rng_of(nl + ld + lt)
    if components:
        return {"total": total, "no_load": rng_of(nl), "load": rng_of(ld), "lt_line": rng_of(lt)}
    return total


def technical_loss_table(transformers: pd.DataFrame, window, energy_out_kwh: pd.Series | None = None,
                         **kw) -> pd.DataFrame:
    """Batch helper. `transformers` needs transformer_id, rating_kva, class and
    optionally lt_length_km, conductor_r_ohm_km, core_loss_w, copper_loss_fl_w."""
    rows = []
    for _, t in transformers.iterrows():
        g = lambda name: t.get(name, None)
        e = None if energy_out_kwh is None else energy_out_kwh.get(t["transformer_id"])
        dtr = DTR(t["transformer_id"], float(t["rating_kva"]), t["class"], energy_out_kwh=e,
                  core_loss_w=g("core_loss_w"), copper_loss_fl_w=g("copper_loss_fl_w"),
                  lt_length_km=g("lt_length_km"), conductor_r_ohm_km=g("conductor_r_ohm_km"))
        lo, mid, hi = technical_loss(dtr, window, **kw)
        rows.append((t["transformer_id"], lo, mid, hi))
    return pd.DataFrame(rows, columns=["transformer_id", "tl_low", "tl_mid", "tl_high"])


# --------------------------------------------------------------------------
# Expected unmetered load (flat-rate agriculture, street lights)
# --------------------------------------------------------------------------
@dataclass
class UnmeteredLoad:
    load_id: str
    connected_kw: float
    kind: str = "agri"                    # 'agri' | 'streetlight'
    assumed_hours_per_day: float = 4.0    # tariff / norm hours for flat-rate billing


def rain_factor(rain_mm, k: float = 0.7, th: float = 40.0):
    """Pump-activity multiplier in [1-k, 1] from trailing 3-day rainfall (mm)."""
    r = np.asarray(rain_mm, dtype=float)
    r3 = np.convolve(r, np.ones(3))[: len(r)]
    return 1.0 - k * np.minimum(1.0, r3 / th)


def expected_unmetered_energy(load: UnmeteredLoad, window, rainfall_mm=None,
                              n_draws: int = 2000, interval: float = 0.90,
                              seed: int | None = None) -> Range:
    """Expected unmetered consumption (kWh) over the window as a WIDE interval.

    agri: connected_kw x assumed hours x utilisation x season x rainfall adjustment.
    `rainfall_mm` = daily array aligned to the window; if missing the interval is wider.
    """
    days = pd.date_range(window[0], window[1], freq="D")
    rng = np.random.default_rng(seed if seed is not None
                                else _seed(load.load_id, window[0], window[1]))
    q = [(1 - interval) / 2 * 100, 50, (1 + interval) / 2 * 100]
    if load.kind == "streetlight":
        hrs = 11.5 + 1.0 * np.cos(2 * np.pi * (days.dayofyear.values - 355) / 365.0)
        on = rng.uniform(0.85, 1.0, (n_draws, 1))
        e = load.connected_kw * on * hrs.sum() * np.exp(rng.normal(0, 0.05, (n_draws, 1)))
        return Range(*[float(v) for v in np.percentile(e, q)])
    sf = np.array([AGRI_SEASON[m] for m in days.month])
    util = rng.uniform(0.5, 0.9, (n_draws, 1))
    if rainfall_mm is not None:
        rain = np.asarray(rainfall_mm, dtype=float)
        k = rng.uniform(0.5, 0.9, (n_draws, 1))
        th = rng.uniform(25, 60, (n_draws, 1))
        r3 = np.convolve(rain, np.ones(3))[: len(rain)][None, :]
        rf = 1.0 - k * np.minimum(1.0, r3 / th)
        sigma = 0.25
    else:
        rf = np.full((1, len(days)), 0.85)
        sigma = 0.40
    scale = np.exp(rng.normal(0, sigma, (n_draws, 1)))
    e = load.connected_kw * util * load.assumed_hours_per_day * (sf[None, :] * rf).sum(1, keepdims=True) * scale
    return Range(*[float(v) for v in np.percentile(e, q)])
