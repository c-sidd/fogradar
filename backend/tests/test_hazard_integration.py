import time
from datetime import UTC, datetime

from test_discovery import create, start, telemetry, until

from app.models.events import Telemetry
from app.models.session import SessionCreate
from app.services.alerts import AlertService


def test_history_snapshot_hazards_and_cleanup(client):
    async def run():
        state = client.app.state
        records = []
        for _ in range(2):
            result = await state.sessions.create(SessionCreate())
            records.append(await state.sessions.authenticate(result.session_id, result.token))
        own_session, other_session = records
        now = time.time()
        own = None
        other = None
        for i in range(3):
            stamp = datetime.fromtimestamp(now - 2 + i, UTC).isoformat()
            a = telemetry(own_session.id, sequence=i + 1, timestamp=stamp)
            a["motion"]["speed_mps"] = 20
            b = telemetry(other_session.id, latitude=28.6701, sequence=i + 1, timestamp=stamp)
            own = await state.vehicles.update(own_session, Telemetry.model_validate(a), own)
            other = await state.vehicles.update(other_session, Telemetry.model_validate(b), other)
        assert len(other["history"]) == 3
        snapshot = await state.vehicles.snapshot(own_session, own)
        peer = snapshot["vehicles"][0]
        assert peer["risk_level"] == "potential_hazard"
        assert {h["kind"] for h in peer["hazards"]} == {"stationary_vehicle", "potential_collision"}
        assert "history" not in peer and "position" not in peer
        other["received_at"] = time.time() - 4
        await state.repository.save_vehicle(other_session, other, time.time() - 4)
        assert (await state.vehicles.snapshot(own_session, own))["vehicles"][0]["hazards"] == []
        await state.repository.delete_session(other_session)
        assert (await state.vehicles.snapshot(own_session, own))["vehicles"] == []

    client.portal.call(run)


def test_websocket_delivers_collision_event(client):
    a, b = create(client, "simulation"), create(client, "simulation")
    with client.websocket_connect("/ws/v1/vehicles") as wa:
        start(wa, a)
        data = telemetry(a["session_id"])
        data["motion"]["speed_mps"] = 20
        wa.send_json(data)
        with client.websocket_connect("/ws/v1/vehicles") as wb:
            start(wb, b)
            data = telemetry(b["session_id"], latitude=28.66965)
            data["motion"]["speed_mps"] = 10
            wb.send_json(data)
            event = until(wa, lambda m: m["type"] == "hazard.alert")
            assert event["kind"] == "potential_collision"
            assert event["environment"] == "simulation"
            assert event["vehicle_id"] == b["session_id"]


def test_notification_cooldown_does_not_hide_snapshot_conditions():
    service = AlertService(10)
    snapshot = {
        "awareness_status": "available",
        "environment": "live",
        "vehicles": [
            {"id": "a", "hazards": [{"kind": "stationary_vehicle", "severity": "caution"}]}
        ],
    }
    assert len(service.events(snapshot, 100)) == 1
    assert service.events(snapshot, 101) == []
    assert len(snapshot["vehicles"][0]["hazards"]) == 1
    assert len(service.events(snapshot, 110)) == 1
    snapshot["awareness_status"] = "stale_location"
    assert service.events(snapshot, 120) == []
