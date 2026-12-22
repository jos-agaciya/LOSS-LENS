import pytest
from losslens import balance, optimise, quality, scoring, simulate

@pytest.fixture(scope="module")
def run():
    data, _ = quality.validate(simulate.simulate())
    bal = balance.reconcile(data)
    return data, bal, scoring.score(data, bal)

def test_intervals_ordered(run):
    b = run[1]
    assert (b.commercial_p10 <= b.commercial_p50).all()
    assert (b.commercial_p50 <= b.commercial_p90).all()

def test_one_pool_for_unmetered(run):
    assert (run[1].unit == "UNMETERED_POOL").sum() == 1

def test_scores_bounded_and_complete(run):
    data, _, s = run
    assert len(s) == len(data["consumers"]) and s.risk_score.between(0, 1).all()

def test_truth_not_used(run):
    data, bal, s = run
    blind = {**data, "consumers": data["consumers"].drop(columns="truth")}
    assert scoring.score(blind, bal).risk_score.equals(s.risk_score)

def test_plan_respects_limits(run):
    p = optimise.plan(run[2], capacity=15, per_dt_cap=3)
    assert len(p) <= 15 and p.groupby("dt_id").size().max() <= 3

def test_missing_column_rejected():
    data = simulate.simulate()
    data["feeder"] = data["feeder"].drop(columns="input_kwh")
    with pytest.raises(ValueError):
        quality.validate(data)
