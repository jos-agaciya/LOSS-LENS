from typing import Protocol, Any


class DataEngineeringInterface(Protocol):
    def process(self, dataset_reference: str, analysis_start: str, analysis_end: str) -> dict[str, Any]: ...


class SimulatorInterface(Protocol):
    def generate(self, seed: int, analysis_start: str, analysis_end: str) -> dict[str, Any]: ...


class PhysicsInterface(Protocol):
    def calculate(self, processed_dataset: dict[str, Any]) -> dict[str, Any]: ...


class AIEngineInterface(Protocol):
    def analyse(self, processed_dataset: dict[str, Any], physics: dict[str, Any], seed: int) -> dict[str, Any]: ...
