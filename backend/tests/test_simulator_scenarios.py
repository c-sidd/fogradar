import sys
from pathlib import Path

import pytest

from app.config import Settings
from app.services.risk_engine import RiskEngine

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "simulator"))
from simulator.runner import backend_origin
from simulator.scenarios import ALLOWED, NAMES, REQUIRED, sample


@pytest.mark.parametrize("scenario", NAMES)
def test_deterministic_scenarios(scenario):
    engine = RiskEngine(Settings())
    history = []
    seen = set()
    latest_target = None
    for t in range(8):
        own_sample, target_sample = sample(scenario, "observer", t), sample(scenario, "target", t)

        def frame(point, t=t):
            return {
                "observed_at": 100 + t,
                "received_at": 100 + t,
                "position": point.position(scenario),
                "motion": {"speed_mps": point.speed_mps, "heading_deg": point.heading_deg},
            }

        own = frame(own_sample)
        if target_sample:
            latest_target = frame(target_sample)
            history.append(latest_target.copy())
            latest_target["history"] = history[:]
        seen.update(h.kind for h in engine.evaluate(own, latest_target, 100 + t))
    assert REQUIRED.get(scenario, set()) <= seen
    assert seen <= ALLOWED.get(scenario, set())


def test_simulator_endpoint_restrictions():
    assert backend_origin("http://127.0.0.1:8000/") == "http://127.0.0.1:8000"
    for url in ("http://example.com", "https://user:pass@host", "https://host/path"):
        with pytest.raises(ValueError):
            backend_origin(url)


async def test_disabled_backend_never_creates_simulator_sessions():
    from unittest.mock import patch

    import httpx
    from simulator.runner import run_scenario

    paths = []

    def respond(request):
        paths.append((request.method, request.url.path))
        return httpx.Response(200, json={"simulation_enabled": False})

    original = httpx.AsyncClient
    transport = httpx.MockTransport(respond)
    with (
        patch(
            "simulator.runner.httpx.AsyncClient",
            lambda **kwargs: original(**kwargs, transport=transport),
        ),
        pytest.raises(RuntimeError, match="disabled"),
    ):
        await run_scenario("stationary", "http://127.0.0.1:8000")
    assert paths == [("GET", "/api/v1/config")]
