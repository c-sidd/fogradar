from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from simulator.console import create_app


def test_console_origin_schema_and_controls():
    with TestClient(create_app(), base_url="http://127.0.0.1:8765") as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/status").json()["synthetic"] is True
        assert client.post("/api/start", json={"scenario": "live"}).status_code == 422
        assert (
            client.post(
                "/api/start",
                json={"scenario": "stationary"},
                headers={"origin": "https://untrusted.example"},
            ).status_code
            == 403
        )
        assert client.get("/", headers={"host": "untrusted.example"}).status_code == 403
        with patch("simulator.console.run_scenario", AsyncMock(return_value={"passed": True})):
            assert client.post("/api/start", json={"scenario": "stationary"}).status_code == 202
        assert client.post("/api/stop").status_code == 200


def test_console_cancellation_cleans_up_and_rejects_second_run():
    import asyncio
    import threading

    entered, cleaned = threading.Event(), threading.Event()

    async def pending(*args, **kwargs):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cleaned.set()

    with (
        patch("simulator.console.run_scenario", pending),
        TestClient(create_app(), base_url="http://127.0.0.1:8765") as client,
    ):
        assert client.post("/api/start", json={"scenario": "normal"}).status_code == 202
        assert entered.wait(2)
        assert client.post("/api/start", json={"scenario": "collision"}).status_code == 409
        assert client.post("/api/stop").status_code == 200
        assert cleaned.is_set()
        assert not client.get("/api/status").json()["running"]
