from typing import Any


class MockDataAdapter:
    def process(self, dataset_reference: str, analysis_start: str, analysis_end: str) -> dict[str, Any]:
        return {"dataset_reference": dataset_reference, "analysis_start": analysis_start, "analysis_end": analysis_end, "is_mock": True, "source_module": "mock-data"}
