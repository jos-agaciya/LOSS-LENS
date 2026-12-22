import os, tempfile
from pathlib import Path
sandbox = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
root = Path(sandbox.name)
os.environ.update(DATA_DIR=str(root), DATABASE_URL="sqlite:///"+(root/"test.db").as_posix(),
 APP_ENV="development", DEMO_MODE="true", INTEGRATION_MODE="mock", DATASET_MODE="simulated", JWT_SECRET_KEY="test"*12)
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.init_db import init_db
from scripts.seed_demo import seed


@pytest.fixture(scope="session")
def client():
    init_db()
    seed()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin_token(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@123"})
    assert response.status_code == 200
    return response.json()["data"]["access_token"]
