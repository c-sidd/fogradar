from copy import deepcopy

import pytest

from app.config import Settings
from app.services.risk_engine import RiskEngine


def frame(t=100, speed=20, north=0, east=0, heading=0, accuracy=3):
    return {
        "observed_at": t,
        "received_at": t,
        "position": {
            "latitude": 28 + north / 111195,
            "longitude": 77 + east / 98178,
            "accuracy_m": accuracy,
        },
        "motion": {"speed_mps": speed, "heading_deg": heading},
    }


def track(speeds, north=100, heading=0):
    history = [frame(98 + i, speed, north, heading=heading) for i, speed in enumerate(speeds)]
    return {**history[-1], "history": history}


def kinds(engine, own, other, now=100):
    return {hazard.kind for hazard in engine.evaluate(own, other, now)}


def test_stationary_confirmation_and_path_filtering():
    e = RiskEngine(Settings())
    assert "stationary_vehicle" in kinds(e, frame(), track([0, 0, 0]))
    assert "stationary_vehicle" not in kinds(e, frame(), track([2, 0, 0]))
    assert "stationary_vehicle" not in kinds(e, frame(), track([0, 0, 0], north=-100))
    other = track([0, 0, 0])
    other["history"][0]["position"]["accuracy_m"] = 100
    assert "stationary_vehicle" not in kinds(e, frame(), other)


def test_braking_requires_two_valid_decelerations_and_expires():
    e = RiskEngine(Settings())
    assert "sudden_braking" in kinds(e, frame(), track([20, 16, 12], north=200))
    for speeds in ([20, 16, 16], [20, 22, 12], [20, 19, 18]):
        assert "sudden_braking" not in kinds(e, frame(), track(speeds))
    other = track([20, 16, 12])
    other["observed_at"] = other["received_at"] = 104
    other["history"].append(frame(104, 12, 100))
    assert "sudden_braking" not in kinds(e, frame(104), other, 104)


def test_collision_metrics_equal_velocity_receding_and_parallel():
    e = RiskEngine(Settings())
    hazards = e.evaluate(frame(), frame(speed=10, north=50), 100)
    collision = next(h for h in hazards if h.kind == "potential_collision")
    assert collision.estimated_ttc_s == pytest.approx(5, abs=0.02)
    assert collision.time_to_closest_approach_s == pytest.approx(5, abs=0.02)
    for other in (
        frame(speed=20, north=50),
        frame(speed=25, north=50),
        frame(speed=10, north=50, east=40),
        frame(speed=10, north=-50),
        frame(speed=10, north=50, heading=180),
    ):
        assert "potential_collision" not in kinds(e, frame(), other)


def test_crossing_trajectory_and_missing_moving_heading():
    e = RiskEngine(Settings())
    assert "potential_collision" in kinds(
        e, frame(speed=10), frame(speed=10, north=50, east=-50, heading=90)
    )
    assert kinds(e, frame(heading=None), frame(speed=10, north=50)) == set()
    assert "stationary_vehicle" in kinds(e, frame(), track([0, 0, 0], heading=None))


@pytest.mark.parametrize("change", ["stale", "accuracy", "combined", "future", "offset"])
def test_uncertain_inputs_suppress_hazards(change):
    e = RiskEngine(Settings())
    own, other = frame(), track([0, 0, 0])
    if change == "stale":
        other["received_at"] = 95
    if change == "accuracy":
        other["position"]["accuracy_m"] = 30
    if change == "combined":
        own["position"]["accuracy_m"] = other["position"]["accuracy_m"] = 11
    if change == "future":
        other["observed_at"] = 101
    if change == "offset":
        other["observed_at"] = 98
    assert kinds(e, own, other) == set()


def test_gaps_fast_samples_and_no_mutation():
    e = RiskEngine(Settings())
    for timestamps in ([90, 99, 100], [99.8, 99.9, 100], [100, 99, 98]):
        history = [frame(t, v) for t, v in zip(timestamps, [20, 15, 10])]
        assert e.signals(history, 100)["deceleration_mps2"] is None
    own, other = frame(), track([0, 0, 0])
    original = deepcopy(other)
    e.evaluate(own, other, 100)
    assert other == original


def test_thresholds_are_configurable():
    own, other = frame(), track([20, 16, 12])
    assert "sudden_braking" not in kinds(
        RiskEngine(Settings(braking_deceleration_mps2=5)), own, other
    )
    with pytest.raises(ValueError):
        Settings(stationary_observations=9)


def test_stationary_rejects_position_drift_despite_zero_reported_speed():
    engine = RiskEngine(Settings())
    history = [frame(98 + i, 0, north=50 * i) for i in range(3)]
    assert not engine.signals(history, 100)["stationary"]
