import fakeredis.aioredis
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_session_lifecycle():
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    with TestClient(create_app(Settings(), redis)) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 200
        response = client.post("/api/v1/sessions", json={"vehicle_type": "truck"})
        assert response.status_code == 201
        assert response.headers["cache-control"] == "no-store"
        data = response.json()
        path = f"/api/v1/sessions/{data['session_id']}"
        assert client.delete(path).status_code == 401
        headers = {"Authorization": f"Bearer {data['token']}"}
        assert client.delete(path, headers=headers).status_code == 204
        assert client.delete(path, headers=headers).status_code == 401


def test_validation_and_simulation_gate():
    redis = fakeredis.aioredis.FakeRedis(decode_responses=True)
    with TestClient(create_app(Settings(session_creations_per_minute=1), redis)) as client:
        assert client.post("/api/v1/sessions", json={"discovery_radius_m": 700}).status_code == 422
        assert (
            client.post("/api/v1/sessions", json={"environment": "simulation"}).status_code == 403
        )
        assert client.post("/api/v1/sessions", json={}).status_code == 201
        assert client.post("/api/v1/sessions", json={}).status_code == 429


def test_synthetic_only_deployment_rejects_live_sessions(client):
    client.app.state.settings.simulation_only = True
    assert client.post("/api/v1/sessions", json={"environment": "live"}).status_code == 403
    assert client.post("/api/v1/sessions", json={"environment": "simulation"}).status_code == 201
