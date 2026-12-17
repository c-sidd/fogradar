import json

import pytest
from starlette.websockets import WebSocketDisconnect
from test_discovery import create, start

from app.services.monitoring import Monitoring


def test_emf_is_aggregate_and_flushes(tmp_path):
    metrics = Monitoring("hackathon")
    metrics.telemetry(0.01)
    metrics.telemetry(0.03)
    metrics.increment("Disconnects")
    path = tmp_path / "metrics.jsonl"
    metrics.flush(str(path), 2, True)
    event = json.loads(path.read_text())
    assert event["TelemetryAccepted"] == 2
    assert event["TelemetryProcessingMs"] == pytest.approx(20)
    assert event["TelemetryProcessingMaxMs"] == pytest.approx(30)
    assert event["ActiveConnections"] == 2
    assert event["BackendReady"] == 1
    assert event["_aws"]["CloudWatchMetrics"][0]["Dimensions"] == [["Service"]]
    assert not any(value in path.read_text() for value in ("latitude", "token", "session_id"))
    assert metrics.event(0, False)["TelemetryAccepted"] == 0


def test_browser_socket_origin_policy(client):
    session = create(client)
    with (
        pytest.raises(WebSocketDisconnect),
        client.websocket_connect(
            "/ws/v1/vehicles", headers={"origin": "https://untrusted.example"}
        ),
    ):
        pass
    client.app.state.settings.allowed_ws_origins = ["https://demo.example"]
    with client.websocket_connect(
        "/ws/v1/vehicles", headers={"origin": "https://demo.example"}
    ) as ws:
        start(ws, session)


def test_native_android_same_origin_without_manual_allowlist(client):
    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles", headers={"origin": "http://testserver"}) as ws:
        start(ws, session)
