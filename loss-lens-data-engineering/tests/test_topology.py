import pandas as pd

from loss_lens_data.topology.lookup import get_consumer_topology
from loss_lens_data.topology.versioning import prepare_topology, find_topology_issues


def test_historical_lookup_and_changed_mapping():
    topology = prepare_topology(pd.DataFrame([
        ["C1", "T1", "F1", "2025-01-01", "2025-03-31", "fixture", 1.0],
        ["C1", "T2", "F2", "2025-04-01", "2025-12-31", "fixture", 1.0],
    ], columns=[
        "consumer_id", "transformer_id", "feeder_id", "valid_from",
        "valid_to", "source_record", "mapping_confidence",
    ]))
    old = get_consumer_topology(topology, "C1", "2025-02-15")
    new = get_consumer_topology(topology, "C1", "2025-05-15")
    assert old["transformer_id"] == "T1"
    assert new["transformer_id"] == "T2"


def test_missing_mapping_lookup():
    topology = prepare_topology(pd.DataFrame([{
        "consumer_id": "C2",
        "transformer_id": None,
        "feeder_id": None,
        "valid_from": "2025-01-01",
        "valid_to": "2025-12-31",
        "source_record": "fixture",
        "mapping_confidence": None,
    }]))
    result = get_consumer_topology(topology, "C2", "2025-06-01")
    assert result["status"] == "resolved"
    issues = find_topology_issues(topology)
    assert "missing_mapping" in set(issues["issue_type"])


def test_overlapping_topology_is_detected():
    topology = prepare_topology(pd.DataFrame([
        ["C1", "T1", "F1", "2025-01-01", "2025-12-31", "fixture", 1.0],
        ["C1", "T2", "F2", "2025-06-01", "", "fixture", 1.0],
    ], columns=[
        "consumer_id", "transformer_id", "feeder_id", "valid_from",
        "valid_to", "source_record", "mapping_confidence",
    ]))
    issues = find_topology_issues(topology)
    assert {"contradictory_or_overlapping_validity"}.issubset(set(issues["issue_type"]))
