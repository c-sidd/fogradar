import time

import pytest
from starlette.websockets import WebSocketDisconnect
from test_discovery import create, snapshot, start, telemetry, until


def test_authentication_and_handshake(client):
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        ws.send_json({"type": "heartbeat.ping"})
        assert ws.receive_json()["code"] == "invalid_handshake"
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1008
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        ws.send_json({"type": "session.start", "session_id": "a" * 32, "token": "wrong"})
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1008


def test_binary_and_oversize_frames(client):
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        ws.send_bytes(b"binary")
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1003
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        ws.send_text("x" * 4097)
        with pytest.raises(WebSocketDisconnect) as error:
            ws.receive_json()
        assert error.value.code == 1009


def test_rate_limit(client):
    session = create(client)
    client.app.state.settings.max_messages_per_second = 2
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        start(ws, session)
        for _ in range(3):
            ws.send_json({"type": "heartbeat.ping"})
        assert until(ws, lambda m: m["type"] == "error")["code"] == "rate_limited"
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_rest_delete_closes_socket(client):
    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        start(ws, session)
        response = client.delete(
            f"/api/v1/sessions/{session['session_id']}",
            headers={"Authorization": f"Bearer {session['token']}"},
        )
        assert response.status_code == 204
        with pytest.raises(WebSocketDisconnect) as error:
            for _ in range(10):
                ws.receive_json()
        assert error.value.code == 1008


def test_expiry_and_token_storage(client):
    session = create(client)

    async def inspect():
        repo = client.app.state.repository
        record = await repo.get_session(session["session_id"])
        raw = await repo.redis.get(repo.key("session", record.id))
        assert session["token"] not in raw
        assert 0 < await repo.redis.ttl(repo.key("session", record.id)) <= 3600
        record.expires_at = time.time() - 1
        await repo.save_session(record)

    client.portal.call(inspect)
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        ws.send_json(
            {
                "type": "session.start",
                "session_id": session["session_id"],
                "token": session["token"],
            }
        )
        with pytest.raises(WebSocketDisconnect):
            ws.receive_json()


def test_idle_and_handshake_timeouts(client):
    client.app.state.settings.handshake_timeout_s = 0.05
    with client.websocket_connect("/ws/v1/vehicles") as ws, pytest.raises(WebSocketDisconnect):
        ws.receive_json()
    client.app.state.settings.idle_timeout_s = 0.1
    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        start(ws, session)
        with pytest.raises(WebSocketDisconnect):
            for _ in range(10):
                ws.receive_json()


def test_staleness_without_new_telemetry(client):
    client.app.state.settings.stale_after_s = 0.1
    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        start(ws, session)
        ws.send_json(telemetry(session["session_id"]))
        snapshot(ws, 0)
        until(
            ws,
            lambda m: (
                m["type"] == "vehicles.snapshot" and m["awareness_status"] == "stale_location"
            ),
        )


def test_redis_failure_is_unavailable(client):
    from unittest.mock import AsyncMock, patch

    from redis.exceptions import ConnectionError

    redis = client.app.state.repository.redis
    with patch.object(redis, "ping", AsyncMock(side_effect=ConnectionError)):
        assert client.get("/ready").status_code == 503
        assert client.get("/health").status_code == 200
    with patch.object(redis, "eval", AsyncMock(side_effect=ConnectionError)):
        assert client.post("/api/v1/sessions", json={}).status_code == 503
