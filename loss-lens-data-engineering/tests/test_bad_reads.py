import pandas as pd

from loss_lens_data.billing.bad_reads import detect_bad_reads
from loss_lens_data.billing.catchup import normalize_catch_up_bills


def test_bad_read_flags_preserve_original():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": -10,
        "reading_type": "locked",
    }])
    result = detect_bad_reads(frame)
    assert result["billed_kwh"].iloc[0] == -10
    assert result["flag_locked_reading"].iloc[0]
    assert result["flag_negative_consumption"].iloc[0]


def test_catch_up_normalization():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-01-01"),
        "billing_end": pd.Timestamp("2025-03-31"),
        "billed_kwh": 300,
        "reading_type": "catch-up",
    }])
    result = normalize_catch_up_bills(frame)
    assert result["is_catch_up_bill"].iloc[0]
    assert result["catch_up_normalization_method"].iloc[0] == "uniform_across_declared_period"


def test_negative_read_is_preserved_for_manual_review():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": -10,
        "reading_type": "normal",
    }])
    result = detect_bad_reads(frame)
    assert result["billed_kwh"].iloc[0] == -10
    assert bool(result["flag_negative_consumption"].iloc[0])
