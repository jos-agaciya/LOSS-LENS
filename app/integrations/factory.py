from app.config import settings
from app.integrations.mocks.mock_data import MockDataAdapter
from app.integrations.mocks.mock_simulator import MockSimulator
from app.integrations.mocks.mock_physics import MockPhysics
from app.integrations.mocks.mock_ai import MockAI


def get_adapters():
    if settings.integration_mode != "mock":
        raise RuntimeError("INTEGRATION_MODE=integrated is unavailable: no configured external adapter modules")
    return MockDataAdapter(), MockSimulator(), MockPhysics(), MockAI()
