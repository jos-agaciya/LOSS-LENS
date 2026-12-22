"""Simulation-only metrics against injected truth, with baselines."""
import numpy as np
import pandas as pd

def evaluate(data, scores, ks=(20, 50)):
    truth = data["consumers"].set_index("consumer_id").truth.eq("theft")
    ranks = {"losslens": scores.risk_score,
             "baseline_drop_only": scores["drop"],
             "baseline_peer_only": scores.peer_gap}
    rows = [dict(method=m, **{f"precision@{k}": truth[s.sort_values(ascending=False).index[:k]].mean()
                              for k in ks}) for m, s in ranks.items()]
    rows.append(dict(method="random", **{f"precision@{k}": truth.mean() for k in ks}))
    return pd.DataFrame(rows)
