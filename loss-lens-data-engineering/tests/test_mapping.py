import pandas as pd

from loss_lens_data.mapping.detector import detect_mapping_suspects


def test_single_residual_not_sufficient():
    residuals = pd.DataFrame([{
        "entity_id": "C1",
        "entity_type": "consumer",
        "observation_date": "2025-04-01",
        "residual_kwh": 100,
    }])
    assert detect_mapping_suspects(residuals).empty


def test_persistent_residual_creates_warning():
    residuals = pd.DataFrame([
        {"entity_id": "C1", "entity_type": "consumer", "observation_date": f"2025-04-{day:02}", "residual_kwh": 80, "suspected_mapping": "TR1"}
        for day in (1, 2, 3)
    ])
    result = detect_mapping_suspects(residuals)
    assert len(result) == 1
    assert "mapping suspicion" in result["mapping_warning"].iloc[0]


def test_rolling_window_excludes_old_residuals():
    residuals = pd.DataFrame([
        {"entity_id": "C1", "entity_type": "consumer", "observation_date": "2024-01-01", "residual_kwh": 80},
        {"entity_id": "C1", "entity_type": "consumer", "observation_date": "2025-04-01", "residual_kwh": 80},
        {"entity_id": "C1", "entity_type": "consumer", "observation_date": "2025-04-02", "residual_kwh": 80},
    ])
    result = detect_mapping_suspects(residuals, rolling_window_days=90)
    assert result.empty
