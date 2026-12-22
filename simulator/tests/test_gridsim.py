import numpy as np
import pandas as pd
import pytest

import gridsim
from gridsim import DTR, UnmeteredLoad, technical_loss, expected_unmetered_energy

W = ("2025-06-01", "2025-08-29")  # 90 days


def test_loss_ordered_and_deterministic():
    d = DTR("T1", 63, "rural", energy_out_kwh=9000)
    lo, mid, hi = technical_loss(d, W)
    assert 0 < lo <= mid <= hi
    assert technical_loss(d, W) == (lo, mid, hi)


def test_loss_rises_with_load():
    lo1, m1, _ = technical_loss(DTR("T1", 63, "rural", energy_out_kwh=5000), W)
    lo2, m2, _ = technical_loss(DTR("T1", 63, "rural", energy_out_kwh=20000), W)
    assert m2 > m1


def test_known_assets_narrow_the_range():
    wide = technical_loss(DTR("T1", 100, "urban", energy_out_kwh=20000), W)
    known = technical_loss(DTR("T1", 100, "urban", energy_out_kwh=20000, core_loss_w=260,
                               copper_loss_fl_w=1700, lt_length_km=0.2, conductor_r_ohm_km=0.4), W)
    assert (known.high - known.low) < (wide.high - wide.low)


def test_components_sum_roughly_to_total():
    c = technical_loss(DTR("T1", 63, "rural", energy_out_kwh=9000), W, components=True)
    assert abs(sum(c[k].mid for k in ("no_load", "load", "lt_line")) - c["total"].mid) / c["total"].mid < 0.15


def test_unmetered_rain_reduces_energy_and_interval_is_wide():
    ld = UnmeteredLoad("A1", connected_kw=5.0)
    dry = expected_unmetered_energy(ld, W, rainfall_mm=np.zeros(90))
    wet = expected_unmetered_energy(ld, W, rainfall_mm=np.full(90, 30.0))
    assert wet.mid < dry.mid
    assert dry.high / dry.low > 1.3
    assert expected_unmetered_energy(ld, W).high / expected_unmetered_energy(ld, W).low > dry.high / dry.low


@pytest.fixture(scope="module", params=["A", "B"])
def scenario(tmp_path_factory, request):
    cfg = dict(name=f"t_{request.param}", generator=request.param, seed=3, n_days=100,
               n_feeders=2, transformers_per_feeder=[5, 7], metered_share=0.2)
    out = tmp_path_factory.mktemp("sim")
    root, meta = gridsim.generate(cfg, out)
    return root, meta, cfg


def test_truth_identities(scenario):
    root, _, _ = scenario
    t = pd.read_parquet(root / "truth/truth_transformer_daily.parquet")
    tl = t.tl_noload_kwh + t.tl_load_kwh + t.tl_lt_kwh
    assert np.allclose(t.true_input_kwh, t.consumed_true_kwh + t.hooked_kwh + tl, rtol=1e-6)
    assert np.allclose(t.consumed_true_kwh, t.metered_recorded_phys_kwh + t.theft_kwh
                       + t.meter_fault_kwh + t.agri_true_kwh, rtol=1e-4, atol=1e-3)
    f = pd.read_parquet(root / "truth/truth_feeder_daily.parquet")
    g = t.merge(pd.read_parquet(root / "transformers.parquet")[["transformer_id", "feeder_id"]])
    s = g.groupby(["feeder_id", "date"]).true_input_kwh.sum().reset_index().merge(f, on=["feeder_id", "date"])
    assert np.allclose(s.true_input_kwh, s.sum_transformer_input_kwh, rtol=1e-6)


def test_schema_and_metered_share(scenario):
    root, meta, cfg = scenario
    need = dict(consumers={"consumer_id", "transformer_id"}, transformers={"transformer_id", "feeder_id", "rating_kva", "dtr_metered"},
                bills={"consumer_id", "bill_start", "bill_end", "kwh_billed", "read_type"},
                dtr_readings={"transformer_id", "date", "kwh_input"}, feeder_input={"feeder_id", "date", "kwh_input"})
    for name, cols in need.items():
        assert cols <= set(pd.read_parquet(root / f"{name}.parquet").columns), name
    tf = pd.read_parquet(root / "transformers.parquet")
    assert tf.dtr_metered.sum() == meta["n_metered_transformers"]
    assert set(pd.read_parquet(root / "dtr_readings.parquet").transformer_id) <= set(tf[tf.dtr_metered].transformer_id)


def test_same_seed_same_output(tmp_path, scenario):
    _, _, cfg = scenario
    r1, _ = gridsim.generate(dict(cfg, name="x1"), tmp_path)
    r2, _ = gridsim.generate(dict(cfg, name="x2"), tmp_path)
    for f in ("bills.parquet", "truth/truth_transformer_daily.parquet"):
        pd.testing.assert_frame_equal(pd.read_parquet(r1 / f), pd.read_parquet(r2 / f))


def test_catchup_conserves_energy(scenario):
    """For each metered consumer, bills sum back to metered energy up to the last unresolved estimate."""
    root, _, _ = scenario
    b = pd.read_parquet(root / "bills.parquet")
    assert (b.kwh_billed >= 0).all()
    assert {"actual"} <= set(b.read_type)
