"""Peer-twin consumer scoring. Unsupervised: a score is a reason to inspect, NOT proof."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from .config import Config

REASONS = {"peer_gap": "uses far less per kW than similar consumers",
           "drop": "sharp fall against own history, beyond peer trend",
           "low_months": "many months far below own typical use"}

def features(data):
    c = data["consumers"].set_index("consumer_id")
    w = data["readings"].pivot_table(index="consumer_id", columns="month", values="billed_kwh")
    w = w.reindex(c.index)
    per_kw = w.div(c.sanctioned_kw, axis=0)
    # peers = same category; season is removed by dividing by the peer median each month
    rel = per_kw / per_kw.groupby(c.category).transform("median").replace(0, np.nan)
    level = rel.median(axis=1)
    roll = rel.T.rolling(3, min_periods=2).median().T
    best_drop = pd.Series(0.0, index=c.index)
    cols = list(rel.columns)
    for i in range(3, len(cols)-2):
        before = rel[cols[:i]].median(axis=1)
        after = rel[cols[i:]].median(axis=1)
        best_drop = np.maximum(best_drop, (1 - after/before.replace(0, np.nan)).fillna(0))
    f = pd.DataFrame({
        "peer_gap": (1 - level).clip(0, 1),
        "drop": best_drop.clip(0, 1),
        "low_months": (roll.lt(0.5 * roll.quantile(0.75, axis=1), axis=0)).mean(axis=1)})
    avg = w.mean(axis=1)
    f["missing_kwh_month"] = (w.quantile(0.8, axis=1) - w.iloc[:, -4:].mean(axis=1)).clip(lower=0)
    peer_expected = avg / level.clip(lower=0.2)
    f["missing_kwh_month"] = np.maximum(f.missing_kwh_month, (peer_expected-avg).clip(lower=0)*0.5)
    return f.fillna(0)

def score(data, balance, cfg=Config()):
    f = features(data)
    X = f[list(REASONS)]
    iso = IsolationForest(n_estimators=200, random_state=cfg.seed).fit(X)
    anomaly = pd.Series(-iso.score_samples(X), index=f.index).rank(pct=True)
    rule = 0.55*f["drop"] + 0.25*f.peer_gap + 0.20*f.low_months
    consumer = 0.7*rule.rank(pct=True) + 0.3*anomaly
    dt = data["consumers"].set_index("consumer_id").dt_id
    loss = balance.set_index("unit").commercial_p50
    pool = loss.get("UNMETERED_POOL", 0.0)
    area = dt.map(loss).fillna(pool).clip(0, 0.3) / 0.3
    f["dt_id"] = dt
    f["risk_score"] = (consumer * (0.4 + 0.6*area)).round(3)
    z = (X - X.median()) / X.std().replace(0, 1)
    f["reason"] = [REASONS[n] for n in z.idxmax(axis=1)]
    return f.sort_values("risk_score", ascending=False)
