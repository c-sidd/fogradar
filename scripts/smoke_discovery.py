"""Two synthetic clients in the simulation namespace; no live traffic is injected."""

import argparse
import asyncio
import json
from datetime import UTC, datetime

import httpx
from websockets.asyncio.client import connect


async def run(base_url: str):
    async with httpx.AsyncClient(base_url=base_url, timeout=10) as client:
        response = await client.get("/api/v1/config")
        response.raise_for_status()
        if not response.json()["simulation_enabled"]:
            raise RuntimeError(
                "Enable FOGRADAR_ALLOW_SIMULATION=true for this isolated smoke test"
            )
        sessions = []
        try:
            for _ in range(2):
                response = await client.post(
                    "/api/v1/sessions", json={"environment": "simulation"}
                )
                response.raise_for_status()
                sessions.append(response.json())
            ws_url = base_url.replace("https://", "wss://", 1).replace(
                "http://", "ws://", 1
            )
            async with (
                connect(ws_url + "/ws/v1/vehicles") as a,
                connect(ws_url + "/ws/v1/vehicles") as b,
            ):
                for socket, session, latitude in zip(
                    (a, b), sessions, (28.6692, 28.6702)
                ):
                    await socket.send(
                        json.dumps(
                            {
                                "type": "session.start",
                                "session_id": session["session_id"],
                                "token": session["token"],
                            }
                        )
                    )
                    ready = json.loads(await asyncio.wait_for(socket.recv(), 5))
                    assert ready["type"] == "session.ready", ready
                    await socket.send(
                        json.dumps(
                            {
                                "type": "telemetry.update",
                                "session_id": session["session_id"],
                                "sequence": 1,
                                "timestamp": datetime.now(UTC).isoformat(),
                                "position": {
                                    "latitude": latitude,
                                    "longitude": 77.4538,
                                    "accuracy_m": 5,
                                },
                                "motion": {"speed_mps": 0, "heading_deg": 0},
                            }
                        )
                    )
                for socket in (a, b):
                    async with asyncio.timeout(5):
                        while True:
                            snapshot = json.loads(await socket.recv())
                            if snapshot.get("vehicles"):
                                vehicle = snapshot["vehicles"][0]
                                assert 100 < vehicle["distance_m"] < 120, snapshot
                                assert snapshot["environment"] == "simulation"
                                break
                print(
                    "PASS: two simulated WebSocket clients discovered each other (~111 m)."
                )
        finally:
            for session in sessions:
                await client.delete(
                    "/api/v1/sessions/" + session["session_id"],
                    headers={"Authorization": "Bearer " + session["token"]},
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    asyncio.run(run(parser.parse_args().base_url.rstrip("/")))
