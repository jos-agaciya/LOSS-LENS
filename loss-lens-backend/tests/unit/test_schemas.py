import pytest
from pydantic import ValidationError
from app.schemas.transformer import TransformerRead


def base(**overrides):
    data = {
        "dtr_id": "DTR-001", "feeder_id": "FDR-001", "dtr_name": "Test",
        "capacity_kva": 100, "metering_status": "UNMETERED",
        "input_energy_source": "ESTIMATED", "resolvability_status": "RESOLVABLE",
        "resolvability_reason": "Test", "risk_score": 50, "risk_level": "MEDIUM",
        "assigned_team": "ENGINEERING",
        "analysis_start": "2026-01-01T00:00:00Z", "analysis_end": "2026-01-31T00:00:00Z",
        "run_id": "run-1", "estimated_input_energy_kwh": 100,
        "lower_bound_kwh": 80, "upper_bound_kwh": 120, "interval_confidence": 0.9,
    }
    data.update(overrides)
    return data


def test_valid_uncertainty():
    assert TransformerRead(**base()).estimated_input_energy_kwh == 100


def test_invalid_interval():
    with pytest.raises(ValidationError):
        TransformerRead(**base(lower_bound_kwh=130, upper_bound_kwh=120))


def test_not_resolvable_has_no_point():
    with pytest.raises(ValidationError):
        TransformerRead(**base(resolvability_status="NOT_RESOLVABLE", input_energy_source="UNAVAILABLE",
                               estimated_input_energy_kwh=100))
