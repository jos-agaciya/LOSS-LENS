import pandas as pd

from loss_lens_data.billing.proration import prorate_across_complete_windows, prorate_billing


def test_partial_period_overlap():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": 300,
        "consumer_class": "unknown",
    }])
    result = prorate_billing(frame, "2025-04-15", "2025-04-30")
    assert result["overlap_days"].iloc[0] == 16
    assert result["prorated_kwh"].iloc[0] == 160
    assert result["proration_method"].iloc[0] == "uniform_daily"


def test_full_period_allocation():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": 300,
        "consumer_class": "unknown",
    }])
    result = prorate_billing(frame, "2025-04-01", "2025-04-30")
    assert result["prorated_kwh"].iloc[0] == 300


def test_profile_allocation_used_when_available(tmp_path):
    import json
    profiles = tmp_path / "profiles.json"
    profiles.write_text(json.dumps({"profiles": {"residential": [1, 1, 1, 1, 1, 1, 1]}}), encoding="utf-8")
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": 300,
        "consumer_class": "residential",
    }])
    result = prorate_billing(frame, "2025-04-15", "2025-04-30", profiles, "profile_then_uniform")
    assert result["proration_method"].iloc[0] == "weekday_profile"
    assert result["profile_source"].iloc[0] is not None
    assert result["prorated_kwh"].iloc[0] == 160


def test_overlapping_windows_are_rejected():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-04-30"),
        "billed_kwh": 300,
        "consumer_class": "unknown",
    }])
    try:
        prorate_across_complete_windows(frame, [
            ("2025-04-01", "2025-04-15"),
            ("2025-04-15", "2025-04-30"),
        ])
    except ValueError as exc:
        assert "overlap" in str(exc)
    else:
        raise AssertionError("Overlapping windows must be rejected")


def test_catch_up_bill_is_allocated_once_across_declared_period():
    frame = pd.DataFrame([{
        "consumer_id": "C1",
        "billing_start": pd.Timestamp("2025-04-01"),
        "billing_end": pd.Timestamp("2025-06-30"),
        "billed_kwh": 300,
        "consumer_class": "unknown",
        "is_catch_up_bill": True,
        "catch_up_quality_flag": "allocated_without_additional_consumption",
        "catch_up_uncertainty": 0.25,
    }])
    result = prorate_billing(frame, "2025-04-01", "2025-06-30")
    assert result["prorated_kwh"].iloc[0] == 300
    assert result["proration_method"].iloc[0] == "catch_up_uniform_across_declared_period"
