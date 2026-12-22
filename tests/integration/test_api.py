import time


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "ok"


def test_login_and_pipeline(client):
    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin@123"})
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    accepted = client.post("/api/v1/pipeline/run", json={"dataset_mode": "simulated", "integration_mode": "mock", "seed": 42}, headers=headers)
    assert accepted.status_code == 202
    run_id = accepted.json()["data"]["run_id"]
    for _ in range(40):
        detail = client.get(f"/api/v1/pipeline/runs/{run_id}", headers=headers)
        if detail.json()["data"]["status"] in ("COMPLETED", "FAILED"):
            break
        time.sleep(0.05)
    assert detail.json()["data"]["status"] == "COMPLETED"
    assert len(client.get("/api/v1/feeders", params={"run_id": run_id}, headers=headers).json()["data"]) == 4
    assert len(client.get("/api/v1/transformers", params={"run_id": run_id, "page_size": 100}, headers=headers).json()["data"]) == 24
    assert client.get("/api/v1/evaluation", params={"run_id": run_id}, headers=headers).json()["data"]["is_mock"] is True
