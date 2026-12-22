import pandas as pd

from loss_lens_data.ingestion.loaders import load_table
from loss_lens_data.ingestion.profiling import profile_dataset
from loss_lens_data.validation.validators import normalize_schema


def test_load_csv_and_normalize(tmp_path):
    source = tmp_path / "billing.csv"
    pd.DataFrame({
        "customer_id": ["C1"],
        "dtr_id": ["T1"],
        "feeder_code": ["F1"],
        "units": [100],
    }).to_csv(source, index=False)
    frame = load_table(source)
    normalized = normalize_schema(frame, {
        "consumer_id": ["consumer_id", "customer_id"],
        "transformer_id": ["transformer_id", "dtr_id"],
        "feeder_id": ["feeder_id", "feeder_code"],
        "billed_kwh": ["billed_kwh", "units"],
    }, "real")
    assert normalized["consumer_id"].iloc[0] == "C1"
    assert normalized["billed_kwh"].iloc[0] == 100


def test_profile_reports_missing_fields():
    frame = pd.DataFrame({"consumer_id": ["C1"], "billed_kwh": [100]})
    profile = profile_dataset(frame, "minimal.csv", "real")
    assert "transformer_id" in profile["conclusions"]["missing"]
    assert profile["electricity_distribution"]["ground_truth_available"] is False


def test_load_excel_parquet_and_json(tmp_path):
    frame = pd.DataFrame({"consumer_id": ["C1"], "billed_kwh": [100]})
    excel_path = tmp_path / "billing.xlsx"
    parquet_path = tmp_path / "billing.parquet"
    json_path = tmp_path / "billing.json"
    frame.to_excel(excel_path, index=False)
    frame.to_parquet(parquet_path, index=False)
    frame.to_json(json_path, orient="records")

    assert load_table(excel_path).iloc[0]["consumer_id"] == "C1"
    assert load_table(parquet_path).iloc[0]["consumer_id"] == "C1"
    assert load_table(json_path).iloc[0]["consumer_id"] == "C1"
