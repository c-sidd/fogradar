import time
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.events import Telemetry
from app.models.session import SessionCreate
from app.services.geospatial import distance_and_bearing


def telemetry(
    sid, latitude=28.6692, longitude=77.4538, sequence=1, accuracy=5, heading=0, timestamp=None
):
    return {
        "type": "telemetry.update",
        "session_id": sid,
        "sequence": sequence,
        "timestamp": timestamp or datetime.now(UTC).isoformat(),
        "position": {"latitude": latitude, "longitude": longitude, "accuracy_m": accuracy},
        "motion": {"speed_mps": 0, "heading_deg": heading},
    }


def create(client, environment="live", radius=500):
    return client.post(
        "/api/v1/sessions", json={"environment": environment, "discovery_radius_m": radius}
    ).json()


def start(ws, session):
    ws.send_json(
        {"type": "session.start", "session_id": session["session_id"], "token": session["token"]}
    )
    assert ws.receive_json()["type"] == "session.ready"


def until(ws, predicate):
    for _ in range(40):
        message = ws.receive_json()
        if predicate(message):
            return message
    pytest.fail("Expected event not received within 40 messages")


def snapshot(ws, count):
    return until(
        ws,
        lambda m: (
            m["type"] == "vehicles.snapshot"
            and m["connected_vehicle_count"] == count
            and m["awareness_status"] == "available"
        ),
    )


def test_two_way_discovery_range_and_disconnect(client):
    a, b = create(client), create(client)
    with client.websocket_connect("/ws/v1/vehicles") as wa:
        start(wa, a)
        wa.send_json(telemetry(a["session_id"], sequence=7))
        with client.websocket_connect("/ws/v1/vehicles") as wb:
            start(wb, b)
            wb.send_json(telemetry(b["session_id"], latitude=28.6755))  # ~700 m north
            assert snapshot(wa, 0)["vehicles"] == []
            wa.send_json({"type": "config.update", "discovery_radius_m": 1000})
            result = snapshot(wa, 1)
            assert result["observer_sequence"] == 7
            found = result["vehicles"][0]
            assert "position" not in found
            assert found["id"] == b["session_id"]
            assert 690 < found["distance_m"] < 710
            assert found["relative_bearing_deg"] == pytest.approx(0, abs=0.01)
            assert snapshot(wb, 0)["vehicles"] == []  # each receiver owns its radius
            wb.send_json({"type": "config.update", "discovery_radius_m": 1000})
            assert snapshot(wb, 1)["vehicles"][0]["id"] == a["session_id"]
            wb.send_json({"type": "session.end"})
            until(wb, lambda m: m["type"] == "session.ended")
        assert snapshot(wa, 0)["vehicles"] == []


def test_simulation_isolation(client):
    live, sim = create(client), create(client, "simulation")
    with client.websocket_connect("/ws/v1/vehicles") as a:
        start(a, live)
        a.send_json(telemetry(live["session_id"]))
        with client.websocket_connect("/ws/v1/vehicles") as b:
            start(b, sim)
            b.send_json(telemetry(sim["session_id"], latitude=28.6693))
            assert snapshot(a, 0)["vehicles"] == []
            assert snapshot(b, 0)["vehicles"] == []


def test_invalid_messages_and_replay(client):
    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles") as ws:
        start(ws, session)
        ws.send_text("not-json")
        assert until(ws, lambda m: m["type"] == "error")["code"] == "invalid_message"
        data = telemetry(session["session_id"])
        ws.send_json(data)
        snapshot(ws, 0)
        ws.send_json(data)
        assert until(ws, lambda m: m["type"] == "error")["code"] == "out_of_order"
        ws.send_json({**data, "session_id": "f" * 32})
        assert until(ws, lambda m: m["type"] == "error")["code"] == "session_mismatch"


def test_duplicate_connection_does_not_delete_owner(client):
    from starlette.websockets import WebSocketDisconnect

    session = create(client)
    with client.websocket_connect("/ws/v1/vehicles") as first:
        start(first, session)
        with client.websocket_connect("/ws/v1/vehicles") as second:
            second.send_json(
                {
                    "type": "session.start",
                    "session_id": session["session_id"],
                    "token": session["token"],
                }
            )
            with pytest.raises(WebSocketDisconnect):
                second.receive_json()
        first.send_json({"type": "heartbeat.ping"})
        assert until(first, lambda m: m["type"] == "heartbeat.pong")


def test_stale_uncertain_and_expired_discovery(client):
    async def run():
        state = client.app.state
        records = []
        for _ in range(2):
            created = await state.sessions.create(SessionCreate())
            records.append(await state.sessions.authenticate(created.session_id, created.token))
        a, b = records
        own = await state.vehicles.update(a, Telemetry.model_validate(telemetry(a.id)), None)
        other = await state.vehicles.update(
            b, Telemetry.model_validate(telemetry(b.id, latitude=28.6693)), None
        )
        other["observed_at"] = time.time() - 4
        await state.repository.save_vehicle(b, other, time.time())
        nearby = (await state.vehicles.snapshot(a, own))["vehicles"]
        assert nearby[0]["stale"] and nearby[0]["risk_level"] == "unknown"
        other["observed_at"] = time.time()
        other["position"]["accuracy_m"] = 100
        await state.repository.save_vehicle(b, other, time.time())
        assert (await state.vehicles.snapshot(a, own))["vehicles"][0]["uncertain"]
        other["observed_at"] = time.time() - 11
        await state.repository.save_vehicle(b, other, time.time() - 11)
        await state.repository.cleanup(time.time())
        assert (await state.vehicles.snapshot(a, own))["vehicles"] == []
        own["position"]["accuracy_m"] = 100
        assert (await state.vehicles.snapshot(a, own))["awareness_status"] == "poor_gps"
        own["observed_at"] = time.time() - 4
        assert (await state.vehicles.snapshot(a, own))["awareness_status"] == "stale_location"

    client.portal.call(run)


def test_validation_plausibility_and_clock(client):
    async def run():
        state = client.app.state
        result = await state.sessions.create(SessionCreate())
        session = await state.sessions.authenticate(result.session_id, result.token)
        old = telemetry(
            session.id, timestamp=datetime.fromtimestamp(time.time() - 60, UTC).isoformat()
        )
        with pytest.raises(ValueError, match="invalid_timestamp"):
            await state.vehicles.update(session, Telemetry.model_validate(old), None)
        own = await state.vehicles.update(
            session, Telemetry.model_validate(telemetry(session.id)), None
        )
        jump = telemetry(session.id, latitude=29, sequence=2)
        with pytest.raises(ValueError, match="implausible_movement"):
            await state.vehicles.update(session, Telemetry.model_validate(jump), own)

    client.portal.call(run)
    data = telemetry("a" * 32, latitude=89)
    with pytest.raises(ValidationError):
        Telemetry.model_validate(data)
    data = telemetry("a" * 32, heading=float("nan"))
    with pytest.raises(ValidationError):
        Telemetry.model_validate(data)


def test_geospatial_math():
    distance, bearing = distance_and_bearing(
        {"latitude": 0, "longitude": 0}, {"latitude": 0, "longitude": 1}
    )
    assert distance == pytest.approx(111195, abs=1)
    assert bearing == pytest.approx(90)
    assert (
        distance_and_bearing({"latitude": 0, "longitude": 0}, {"latitude": 0, "longitude": 0})[0]
        == 0
    )
