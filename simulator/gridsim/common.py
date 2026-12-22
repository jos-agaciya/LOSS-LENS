"""Shared simulator machinery used by generators A and B."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from . import physics as ph

SCHEMA_VERSION = "0.1"

DEFAULTS = dict(
    name="scenario", generator="A", seed=0, start_date="2025-04-01", n_days=365,
    burn_in_days=60,
    n_feeders=3, transformers_per_feeder=[12, 20],
    feeder_class_probs={"urban": 0.34, "rural": 0.66},
    ratings={"urban": [63, 100, 200, 315], "rural": [16, 25, 63, 100]},
    consumers_per_kva=[0.5, 1.2],
    consumer_mix={
        "urban": {"domestic": 0.82, "commercial": 0.15, "industry": 0.03},
        "rural": {"domestic": 0.70, "commercial": 0.07, "agri_flat": 0.20, "industry": 0.03},
    },
    metered_share=0.10,              # share of transformers that have a DTR meter (0.03 - 0.30)
    asset_missing_frac=0.40,         # share of transformers with missing nameplate / LT data
    ht_loss_frac=[0.01, 0.03],       # 11 kV line loss as share of feeder input
    billing=dict(bimonthly_share=0.0, p_estimated=0.05, p_average=0.03, p_locked=0.02,
                 assumed_agri_hours=4.0),
    events=dict(theft_tf_rate=0.25, theft_consumer_share=[0.10, 0.30], hooking_prob=0.5,
                hooking_kw_per_kva=[0.01, 0.06], gis_wrong_link_rate=0.02,
                gis_late_update_rate=0.01, meter_fault_rate=0.02),
    dtr_noise=0.005, dtr_missing_day_rate=0.01, feeder_noise=0.002,
)

# (median daily kWh, log-sigma) and load factor by consumer kind
CONS_MEAN = {("domestic", "urban"): (6.0, 0.5), ("domestic", "rural"): (2.5, 0.5),
             ("commercial", "urban"): (18.0, 0.7), ("commercial", "rural"): (8.0, 0.7),
             ("industry", "urban"): (90.0, 0.6), ("industry", "rural"): (70.0, 0.6)}
CONS_LF = {"domestic": 0.15, "commercial": 0.30, "industry": 0.50, "agri_flat": 0.30}


def _merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(src) -> dict:
    if isinstance(src, dict):
        return _merge(DEFAULTS, src)
    import yaml
    with open(src) as f:
        return _merge(DEFAULTS, yaml.safe_load(f))


def agg(M, link, T):
    """Sum consumer-day matrix M (C,D) into transformer-day (T,D) using link (C,D)."""
    out = np.zeros((T, M.shape[1]))
    for j in range(M.shape[1]):
        out[:, j] = np.bincount(link[:, j], weights=M[:, j], minlength=T)
    return out


def event(d, kind, team, tf=None, cons=None, s=None, e=None, mag=None, detail=""):
    D = d.D
    d.events.append(dict(
        event_type=kind, owner_team=team,
        transformer_id=None if tf is None else d.tf_ids[tf],
        consumer_id=None if cons is None else d.c_ids[cons],
        start_date=None if s is None else pd.Timestamp(d.dates[min(s, D - 1)]),
        end_date=None if e is None else pd.Timestamp(d.dates[min(e, D) - 1]),
        magnitude=mag, detail=detail))


def gen_rain(rng, dates, F):
    D = len(dates)
    month = pd.DatetimeIndex(dates).month.values
    monsoon = (month >= 6) & (month <= 9)
    p = np.where(monsoon, 0.55, np.where((month == 10) | (month == 5), 0.15, 0.04))
    mean = np.where(monsoon, 14.0, 8.0)
    return np.stack([(rng.random(D) < p) * rng.exponential(mean) for _ in range(F)])


def build_draft(cfg, rng):
    d = SimpleNamespace(cfg=cfg, events=[])
    d.burn = cfg["burn_in_days"]
    d.D = cfg["n_days"] + d.burn
    start = np.datetime64(cfg["start_date"], "D")
    d.dates = start - np.timedelta64(d.burn, 'D') + np.arange(d.D).astype('timedelta64[D]')
    di = pd.DatetimeIndex(d.dates)
    d.month, d.doy, d.dow = di.month.values, di.dayofyear.values, di.dayofweek.values
    F = cfg["n_feeders"]
    d.f_ids = [f"F{i + 1:03d}" for i in range(F)]
    classes = list(cfg["feeder_class_probs"])
    pr = np.array([cfg["feeder_class_probs"][c] for c in classes], float)
    f_cls = rng.choice(classes, size=F, p=pr / pr.sum())
    d.f_cls = f_cls
    d.f_ht = rng.uniform(*cfg["ht_loss_frac"], F)

    tf = []
    for f in range(F):
        for _ in range(int(rng.integers(cfg["transformers_per_feeder"][0],
                                        cfg["transformers_per_feeder"][1] + 1))):
            rating = float(rng.choice(cfg["ratings"][f_cls[f]]))
            tf.append(dict(feeder_idx=f, cls=f_cls[f], rating_kva=rating,
                           **{"true_" + k: v for k, v in ph.sample_true_params(rng, f_cls[f], rating).items()}))
    d.tf = pd.DataFrame(tf)
    T = len(d.tf)
    d.tf_ids = [f"T{i + 1:04d}" for i in range(T)]
    d.tf_feeder = d.tf.feeder_idx.values
    d.tf_rating = d.tf.rating_kva.values
    d.tf_urban = (d.tf.cls == "urban").values

    kinds, base_tf, mean, kw, cyc, off = [], [], [], [], [], []
    for t, row in enumerate(d.tf.itertuples()):
        n = max(5, int(round(row.rating_kva * rng.uniform(*cfg["consumers_per_kva"]))))
        mix = cfg["consumer_mix"][row.cls]
        names = list(mix)
        p = np.array([mix[k] for k in names], float)
        for k in rng.choice(names, size=n, p=p / p.sum()):
            if k == "agri_flat":
                m, w = np.nan, rng.uniform(2.2, 7.5)
            else:
                med, sig = CONS_MEAN[(k, row.cls)]
                m = med * np.exp(rng.normal(0, sig))
                w = m / (24 * CONS_LF[k])
            L = 60 if (row.cls == "rural" and rng.random() < cfg["billing"]["bimonthly_share"]) else 30
            kinds.append(k); base_tf.append(t); mean.append(m); kw.append(w)
            cyc.append(L); off.append(int(rng.integers(0, L)))
    C = len(kinds)
    d.c_ids = [f"C{i + 1:06d}" for i in range(C)]
    d.c_kind = np.array(kinds)
    d.c_agri = d.c_kind == "agri_flat"
    d.c_base_tf = np.array(base_tf)
    d.c_feeder = d.tf_feeder[d.c_base_tf]
    d.c_mean, d.c_kw = np.array(mean), np.array(kw)
    d.c_cycle, d.c_offset = np.array(cyc), np.array(off)
    d.rain = gen_rain(rng, d.dates, F)
    d.phys = np.repeat(d.c_base_tf[:, None], d.D, 1).astype(np.int16)
    d.rec = d.phys.copy()
    d.theft_mult = np.ones((C, d.D), np.float32)
    d.fault_mult = np.ones((C, d.D), np.float32)
    d.hooked = np.zeros((T, d.D))
    return d


def members(d, t):
    return np.where((d.c_base_tf == t) & (~d.c_agri))[0]


def apply_topology_events(d, rng):
    ev, C, T, D = d.cfg["events"], len(d.c_ids), len(d.tf_ids), d.D
    same_feeder = lambda c: np.where((d.tf_feeder == d.c_feeder[c]) & (np.arange(T) != d.c_base_tf[c]))[0]
    for c in np.where(rng.random(C) < ev["gis_wrong_link_rate"])[0]:
        cand = same_feeder(c) if rng.random() < 0.8 else np.where(d.tf_feeder != d.c_feeder[c])[0]
        if len(cand):
            w = int(rng.choice(cand))
            d.rec[c, :] = w
            event(d, "gis_wrong_link", "Registry", tf=int(d.c_base_tf[c]), cons=int(c), s=0, e=D,
                  detail=f"recorded on {d.tf_ids[w]}")
    for c in np.where(rng.random(C) < ev["gis_late_update_rate"])[0]:
        cand = same_feeder(c)
        if not len(cand) or d.rec[c, 0] != d.c_base_tf[c]:
            continue
        new = int(rng.choice(cand))
        d1 = d.burn + int(rng.integers(0, int(0.7 * (D - d.burn))))
        d2 = min(D, d1 + int(rng.integers(30, 151)))
        d.phys[c, d1:] = new
        d.rec[c, d2:] = new
        event(d, "gis_late_update", "Registry", tf=new, cons=int(c), s=d1, e=d2,
              detail=f"moved from {d.tf_ids[int(d.c_base_tf[c])]}, record updated late")


def apply_meter_faults(d, rng):
    ev, D = d.cfg["events"], d.D
    for c in np.where((rng.random(len(d.c_ids)) < ev["meter_fault_rate"]) & (~d.c_agri))[0]:
        s = d.burn + int(rng.integers(0, D - d.burn - 30))
        e = min(D, s + int(rng.integers(30, 121)))
        dead = rng.random() < 0.6
        m = 0.0 if dead else float(rng.uniform(0.5, 0.8))
        d.fault_mult[c, s:e] = m
        event(d, "meter_fault", "Engineering", tf=int(d.phys[c, s]), cons=int(c), s=s, e=e, mag=m,
              detail="dead meter" if dead else "slow meter")


def make_bills(d, rng):
    b, C, D = d.cfg["billing"], len(d.c_ids), d.D
    cum = np.concatenate([np.zeros((C, 1)), np.cumsum(d.recorded, 1)], 1)
    rows, desk = [], []
    pe, pa, pl = b["p_estimated"], b["p_average"], b["p_locked"]
    date = lambda i: pd.Timestamp(d.dates[i])
    for c in range(C):
        L, o = int(d.c_cycle[c]), int(d.c_offset[c])
        pend, billed_since, hist, k = None, 0.0, [], 0
        while o + (k + 1) * L <= D:
            s, e = o + k * L, o + (k + 1) * L
            true_sum = cum[c, e] - cum[c, s]
            if d.c_agri[c]:
                rows.append((d.c_ids[c], date(s), date(e - 1), d.c_kw[c] * b["assumed_agri_hours"] * L, "flat"))
            else:
                u = rng.random()
                if k == 0 or u >= pe + pa + pl:
                    if pend is not None:
                        bs, kwh, rt = pend, max(0.0, cum[c, e] - cum[c, pend] - billed_since), "catchup"
                    else:
                        bs, kwh, rt = s, true_sum, "actual"
                    hist.append((cum[c, e] - cum[c, bs]) / (e - bs))
                    pend, billed_since = None, 0.0
                else:
                    bs = s
                    if u < pe:
                        kwh, rt = hist[-1] * L * rng.uniform(0.85, 1.15), "estimated"
                    elif u < pe + pa:
                        kwh, rt = float(np.mean(hist[-3:])) * L, "average"
                    else:
                        kwh, rt = 0.0, "locked"
                    pend = s if pend is None else pend
                    billed_since += kwh
                    desk.append(dict(event_type=rt + "_read", owner_team="Desk", transformer_id=d.tf_ids[int(d.phys[c, s])],
                                     consumer_id=d.c_ids[c], start_date=date(s), end_date=date(e - 1),
                                     magnitude=kwh - true_sum, detail="billed minus metered"))
                rows.append((d.c_ids[c], date(bs), date(e - 1), kwh, rt))
            k += 1
    bills = pd.DataFrame(rows, columns=["consumer_id", "bill_start", "bill_end", "kwh_billed", "read_type"])
    bills = bills[bills.bill_end >= pd.Timestamp(d.dates[d.burn])].reset_index(drop=True)
    bills.insert(0, "bill_id", [f"B{i + 1:07d}" for i in range(len(bills))])
    return bills, desk


def _intervals(link, ids_c, tf_ids, dates, b):
    out = []
    for c in range(link.shape[0]):
        row = link[c, b:]
        cuts = [0] + (np.flatnonzero(np.diff(row)) + 1).tolist() + [len(row)]
        for i in range(len(cuts) - 1):
            last = i == len(cuts) - 2
            out.append((ids_c[c], tf_ids[int(row[cuts[i]])], pd.Timestamp(dates[b + cuts[i]]),
                        pd.NaT if last else pd.Timestamp(dates[b + cuts[i + 1] - 1])))
    return pd.DataFrame(out, columns=["consumer_id", "transformer_id", "valid_from", "valid_to"])


def finalize(d, rng, out_root):
    cfg, T, C, D, b = d.cfg, len(d.tf_ids), len(d.c_ids), d.D, d.burn
    true = d.true.astype(float)
    rec = true * d.theft_mult * d.fault_mult
    rec[d.c_agri] = 0.0                       # flat-rate agri consumers have no meter
    d.recorded = rec
    thr = cfg["billing"]["assumed_agri_hours"]
    flat = np.where(d.c_agri, d.c_kw * thr, 0.0)[:, None] * np.ones((1, D))

    consumed = agg(true, d.phys, T)
    rec_phys, rec_recl = agg(rec, d.phys, T), agg(rec, d.rec, T)
    theft = agg(true * (1 - d.theft_mult) * (~d.c_agri)[:, None], d.phys, T)
    fault = agg(true * d.theft_mult * (1 - d.fault_mult) * (~d.c_agri)[:, None], d.phys, T)
    agri_true = agg(true * d.c_agri[:, None], d.phys, T)
    agri_flat = agg(flat, d.phys, T)
    e_out = consumed + d.hooked
    col = lambda k: d.tf["true_" + k].values[:, None]
    nl, ld, lt = ph.loss_components(e_out, 24.0, d.tf_rating[:, None], col("p0_w"), col("pcu_fl_w"),
                                    col("lt_km"), col("r_ohm_km"), col("lf"), col("pf"), col("dist"),
                                    col("imbalance"))
    tf_in = e_out + nl + ld + lt

    F = len(d.f_ids)
    onehot = np.zeros((F, T)); onehot[d.tf_feeder, np.arange(T)] = 1
    sum_in = onehot @ tf_in
    feeder_true = sum_in / (1 - d.f_ht[:, None])
    feeder_obs = feeder_true * np.exp(rng.normal(0, cfg["feeder_noise"], feeder_true.shape))

    n_m = int(min(T, max(1, round(cfg["metered_share"] * T))))
    metered = np.sort(rng.choice(T, n_m, replace=False))
    is_m = np.zeros(T, bool); is_m[metered] = True

    sl = slice(b, D)
    dts = pd.to_datetime(d.dates[sl])
    n = D - b
    tid = np.repeat(d.tf_ids, n)
    truth_tf = pd.DataFrame({
        "transformer_id": tid, "date": np.tile(dts, T),
        "true_input_kwh": tf_in[:, sl].ravel(), "tl_noload_kwh": nl[:, sl].ravel(),
        "tl_load_kwh": ld[:, sl].ravel(), "tl_lt_kwh": lt[:, sl].ravel(),
        "consumed_true_kwh": consumed[:, sl].ravel(), "hooked_kwh": d.hooked[:, sl].ravel(),
        "theft_kwh": theft[:, sl].ravel(), "meter_fault_kwh": fault[:, sl].ravel(),
        "agri_true_kwh": agri_true[:, sl].ravel(), "agri_flat_billed_kwh": agri_flat[:, sl].ravel(),
        "metered_recorded_phys_kwh": rec_phys[:, sl].ravel(),
        "metered_recorded_reclink_kwh": rec_recl[:, sl].ravel(),
        "mapping_net_kwh": (rec_recl - rec_phys)[:, sl].ravel()})
    truth_feeder = pd.DataFrame({
        "feeder_id": np.repeat(d.f_ids, n), "date": np.tile(dts, F),
        "feeder_input_kwh": feeder_true[:, sl].ravel(), "sum_transformer_input_kwh": sum_in[:, sl].ravel(),
        "ht_loss_kwh": (feeder_true - sum_in)[:, sl].ravel()})

    bills, desk = make_bills(d, rng)
    cons = pd.DataFrame({
        "consumer_id": d.c_ids, "transformer_id": [d.tf_ids[i] for i in d.rec[:, b]],
        "consumer_class": d.c_kind, "connected_load_kw": d.c_kw.round(3),
        "has_meter": ~d.c_agri, "billing_cycle_days": d.c_cycle})
    miss_lt = rng.random(T) < cfg["asset_missing_frac"]
    miss_cu = rng.random(T) < cfg["asset_missing_frac"]
    nm = lambda x, r: x * rng.uniform(1 - r, 1 + r, T)
    tfs = pd.DataFrame({
        "transformer_id": d.tf_ids, "feeder_id": [d.f_ids[i] for i in d.tf_feeder],
        "class": d.tf.cls.values, "rating_kva": d.tf_rating, "dtr_metered": is_m,
        "lt_length_km": np.where(miss_lt, np.nan, nm(d.tf.true_lt_km.values, 0.05)),
        "conductor_r_ohm_km": np.where(miss_lt, np.nan, nm(d.tf.true_r_ohm_km.values, 0.05)),
        "core_loss_w": np.where(miss_cu, np.nan, nm(d.tf.true_p0_w.values, 0.08)),
        "copper_loss_fl_w": np.where(miss_cu, np.nan, nm(d.tf.true_pcu_fl_w.values, 0.08))})
    feeders = pd.DataFrame({"feeder_id": d.f_ids, "class": d.f_cls})
    dtr = pd.DataFrame({"transformer_id": np.repeat(np.array(d.tf_ids)[metered], n),
                        "date": np.tile(dts, n_m),
                        "kwh_input": (tf_in[metered][:, sl] * (1 + rng.normal(0, cfg["dtr_noise"], (n_m, n)))).ravel()})
    dtr = dtr[rng.random(len(dtr)) > cfg["dtr_missing_day_rate"]].reset_index(drop=True)
    feeder_in = pd.DataFrame({"feeder_id": np.repeat(d.f_ids, n), "date": np.tile(dts, F),
                              "kwh_input": feeder_obs[:, sl].ravel()})
    weather = pd.DataFrame({"feeder_id": np.repeat(d.f_ids, n), "date": np.tile(dts, F),
                            "rain_mm": d.rain[:, sl].ravel()})
    topo = _intervals(d.rec, d.c_ids, d.tf_ids, d.dates, b)
    topo_true = _intervals(d.phys, d.c_ids, d.tf_ids, d.dates, b)
    events = pd.DataFrame(d.events + desk)

    root = Path(out_root) / cfg["name"]
    (root / "truth").mkdir(parents=True, exist_ok=True)
    for name, df in dict(consumers=cons, transformers=tfs, feeders=feeders, topology=topo, bills=bills,
                         dtr_readings=dtr, feeder_input=feeder_in, weather=weather).items():
        df.to_parquet(root / f"{name}.parquet", index=False)
    for name, df in dict(truth_transformer_daily=truth_tf, truth_feeder_daily=truth_feeder,
                         truth_events=events, truth_topology_physical=topo_true).items():
        df.to_parquet(root / "truth" / f"{name}.parquet", index=False)
    meta = dict(schema_version=SCHEMA_VERSION, config=cfg, n_feeders=F, n_transformers=T, n_consumers=C,
                n_metered_transformers=n_m, metered_share_actual=n_m / T,
                true_tech_loss_share=float((nl + ld + lt)[:, sl].sum() / tf_in[:, sl].sum()),
                true_nontech_share=float((d.hooked + theft + fault)[:, sl].sum() / tf_in[:, sl].sum()))
    (root / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return root, meta
