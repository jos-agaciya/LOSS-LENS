import pandas as pd

from loss_lens_data.quality.scoring import feeder_quality_metrics


def test_feeder_quality_aggregation():
    records = pd.DataFrame([
        {"feeder_id": "F1", "consumer_id": "C1", "transformer_id": "T1", "proration_uncertainty": 0.1, "quality_flags": "ok", "is_catch_up_bill": False},
        {"feeder_id": "F1", "consumer_id": "C2", "transformer_id": None, "proration_uncertainty": 0.5, "quality_flags": "flag_locked_reading", "is_catch_up_bill": True},
    ])
    result = feeder_quality_metrics(records)
    assert result["total_consumers"].iloc[0] == 2
    assert result["catch_up_bill_count"].iloc[0] == 1
    assert 0 <= result["overall_data_quality_score"].iloc[0] <= 100
