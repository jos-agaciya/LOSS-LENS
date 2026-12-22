from typing import Any


class MockPhysics:
    def calculate(self, processed_dataset: dict[str, Any]) -> dict[str, Any]:
        feeders = {}
        for i in range(1, 5):
            fid = f"FDR-{i:03d}"
            feeders[fid] = {"technical_loss_kwh": 180.0 + i * 35, "legitimate_unmetered_kwh": 320.0 + i * 20}
        return {"feeders": feeders, "is_mock": True, "source_module": "mock-physics"}
