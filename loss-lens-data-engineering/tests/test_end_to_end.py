from loss_lens_data.pipeline.runner import run_pipeline
from pathlib import Path
import yaml


def test_simulated_end_to_end():
    result = run_pipeline("config/pipeline.yaml")
    assert result["run_id"]
    assert result["source_type"] == "simulated"
    assert result["energy_conservation"]["all_consumers_conserved"]


def test_external_absolute_config_uses_same_pipeline(tmp_path):
    root = Path(__file__).resolve().parents[1]
    external_output = tmp_path / "external-output"
    config = {
        "project_root": str(root),
        "pipeline_version": "1.0.0",
        "input": str(root / "data" / "simulated" / "simulated_billing.csv"),
        "format": "csv",
        "source_type": "simulated",
        "topology": str(root / "data" / "simulated" / "simulated_topology.csv"),
        "profiles": str(root / "data" / "simulated" / "simulated_profiles.json"),
        "target_window": {"start": "2025-04-01", "end": "2025-06-30"},
        "proration": {
            "method": "profile_then_uniform",
            "conservation_tolerance_kwh": 0.001,
            "unknown_profile_uncertainty_kwh": 0.20,
            "profile_uncertainty": 0.10,
            "catch_up_uncertainty": 0.25,
        },
        "quality": {},
        "output": str(external_output),
    }
    config_path = tmp_path / "external-pipeline.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    result = run_pipeline(config_path)
    assert result["source_type"] == "simulated"
    assert result["energy_conservation"]["all_consumers_conserved"]
