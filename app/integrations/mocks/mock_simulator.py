from typing import Any


class MockSimulator:
    def generate(self, seed: int, analysis_start: str, analysis_end: str) -> dict[str, Any]:
        return {
            "dataset_reference": f"mock://simulated/{seed}",
            "ground_truth_reference": f"mock://ground-truth/{seed}",
            "is_mock": True,
            "seed": seed,
            "analysis_start": analysis_start,
            "analysis_end": analysis_end,
        }
