import asyncio
import json
import time
from contextlib import AsyncExitStack, suppress
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import httpx
from websockets.asyncio.client import connect

from .scenarios import ALLOWED, NAMES, REQUIRED, sample


def backend_origin(raw: str) -> str:
    url = urlsplit(raw)
    if (
        url.username
        or url.password
        or url.path not in ("", "/")
        or url.query
        or url.fragment
        or url.scheme not in ("http", "https")
        or not url.hostname
    ):
        raise ValueError(
            "Backend must be an HTTP(S) origin without credentials or paths"
        )
    if url.scheme == "http" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Use HTTPS for a remote backend")
    return urlunsplit((url.scheme, url.netloc, "", "", ""))


async def run_scenario(
    scenario: str, base_url: str, steps: int = 8, on_progress=None
) -> dict:
    if scenario not in NAMES or not 6 <= steps <= 15:
        raise ValueError("Choose a built-in scenario and 6–15 one-second observations")
    base_url = backend_origin(base_url)
    report = {
        "scenario": scenario,
        "synthetic": True,
        "environment": "simulation",
        "steps": steps,
        "observed_kinds": [],
        "alert_count": 0,
        "passed": False,
        "latest_snapshot": None,
        "discovered_participant": False,
    }
    seen = set()
    receivers = []
    sessions = []
    started = time.monotonic()
    async with httpx.AsyncClient(base_url=base_url, timeout=5) as client:
        config = await client.get("/api/v1/config")
        config.raise_for_status()
        if not config.json().get("simulation_enabled"):
            raise RuntimeError(
                "Backend simulation is disabled; no sessions were created"
            )
        async with AsyncExitStack() as stack:
            try:
                sockets = {}
                for role in ("observer", "target"):
                    response = await client.post(
                        "/api/v1/sessions",
                        json={
                            "vehicle_type": "car" if role == "observer" else "truck",
                            "discovery_radius_m": 500,
                            "environment": "simulation",
                        },
                    )
                    response.raise_for_status()
                    credentials = response.json()
                    sessions.append(credentials)
                    ws_url = base_url.replace("https://", "wss://", 1).replace(
                        "http://", "ws://", 1
                    )
                    socket = await stack.enter_async_context(
                        connect(
                            ws_url + "/ws/v1/vehicles", open_timeout=5, close_timeout=2
                        )
                    )
                    sockets[role] = socket, credentials
                    await socket.send(
                        json.dumps(
                            {
                                "type": "session.start",
                                "session_id": credentials["session_id"],
                                "token": credentials["token"],
                            }
                        )
                    )
                    ready = json.loads(await asyncio.wait_for(socket.recv(), 5))
                    if (
                        ready.get("type") != "session.ready"
                        or ready.get("environment") != "simulation"
                    ):
                        raise RuntimeError("Simulator refused a non-simulation session")

                    async def receive(ws=socket, actor=role):
                        async for raw in ws:
                            message = json.loads(raw)
                            if message.get("type") == "error":
                                raise RuntimeError(
                                    "Backend rejected synthetic telemetry"
                                )
                            if (
                                message.get("type")
                                in ("vehicles.snapshot", "hazard.alert")
                                and message.get("environment") != "simulation"
                            ):
                                raise RuntimeError(
                                    "Simulator received a non-simulation event"
                                )
                            if actor != "observer":
                                continue
                            if message.get("type") == "vehicles.snapshot":
                                report["latest_snapshot"] = message
                                if message.get("vehicles"):
                                    report["discovered_participant"] = True
                                for peer in message.get("vehicles", []):
                                    seen.update(
                                        h["kind"] for h in peer.get("hazards", [])
                                    )
                            if message.get("type") == "hazard.alert":
                                report["alert_count"] += 1
                                seen.add(message["kind"])
                            report["observed_kinds"] = sorted(seen)
                            if on_progress:
                                on_progress(dict(report))

                    receivers.append(asyncio.create_task(receive()))
                clock = asyncio.get_running_loop()
                beginning = clock.time()
                for step in range(steps):
                    await asyncio.sleep(max(0, beginning + step - clock.time()))
                    for task in receivers:
                        if task.done():
                            task.result()
                            raise RuntimeError("Simulator socket ended unexpectedly")
                    for role, (socket, credentials) in sockets.items():
                        point = sample(scenario, role, step)
                        if point is None:
                            await socket.send(json.dumps({"type": "heartbeat.ping"}))
                            continue
                        await socket.send(
                            json.dumps(
                                {
                                    "type": "telemetry.update",
                                    "session_id": credentials["session_id"],
                                    "sequence": step + 1,
                                    "timestamp": datetime.now(UTC).isoformat(),
                                    "position": point.position(scenario),
                                    "motion": {
                                        "speed_mps": point.speed_mps,
                                        "heading_deg": point.heading_deg,
                                    },
                                }
                            )
                        )
                await asyncio.sleep(1.2)
                for task in receivers:
                    if task.done():
                        task.result()
                        raise RuntimeError("Simulator socket ended unexpectedly")
                report["observed_kinds"] = sorted(seen)
                latest = report["latest_snapshot"]
                discovered = bool(latest and latest.get("vehicles"))
                stale_ok = scenario != "stale" or (
                    latest
                    and latest["awareness_status"] == "available"
                    and all(
                        peer["stale"] and not peer["hazards"]
                        for peer in latest["vehicles"]
                    )
                )
                discovery_ok = (
                    report["discovered_participant"]
                    if scenario == "stale"
                    else discovered
                )
                report["passed"] = bool(
                    discovery_ok
                    and REQUIRED.get(scenario, set()) <= seen
                    and seen <= ALLOWED.get(scenario, set())
                    and stale_ok
                )
                report["duration_s"] = round(time.monotonic() - started, 3)
                return report
            finally:
                for task in receivers:
                    task.cancel()
                await asyncio.gather(*receivers, return_exceptions=True)
                for credentials in sessions:
                    with suppress(httpx.HTTPError):
                        await client.delete(
                            "/api/v1/sessions/" + credentials["session_id"],
                            headers={"Authorization": "Bearer " + credentials["token"]},
                        )
