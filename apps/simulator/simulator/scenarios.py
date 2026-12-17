"""Deterministic kinematics in metres/seconds, never physical driving instructions."""

from dataclasses import dataclass

NAMES = (
    "normal",
    "stationary",
    "braking",
    "collision",
    "opposite",
    "poor_gps",
    "stale",
)
REQUIRED = {
    "stationary": {"stationary_vehicle"},
    "braking": {"sudden_braking"},
    "collision": {"potential_collision"},
}
ALLOWED = {
    "stationary": {"stationary_vehicle", "potential_collision"},
    "braking": {"sudden_braking", "potential_collision"},
    "collision": {"potential_collision"},
}


@dataclass(frozen=True)
class Sample:
    north_m: float
    speed_mps: float
    heading_deg: float | None = 0
    accuracy_m: float = 3

    def position(self, scenario: str) -> dict:
        # Separate built-in scenarios geographically to avoid cross-scenario traffic.
        latitude = 28 + NAMES.index(scenario) * 0.03
        return {
            "latitude": latitude + self.north_m / 111195,
            "longitude": 77.0,
            "accuracy_m": self.accuracy_m,
        }


def sample(scenario: str, role: str, t: float) -> Sample | None:
    if scenario not in NAMES or role not in ("observer", "target"):
        raise ValueError("Unknown scenario or role")
    if role == "observer":
        return Sample(20 * t, 20)
    if scenario == "stationary":
        return Sample(200, 0, None)
    if scenario == "braking":
        elapsed = min(5, max(0, t - 2))
        north = 150 + 20 * min(t, 2) + 20 * elapsed - 2 * elapsed**2
        return Sample(north, max(0, 20 - 4 * elapsed))
    if scenario == "collision":
        return Sample(80 + 10 * t, 10)
    if scenario == "opposite":
        return Sample(200 - 20 * t, 20, 180)
    if scenario == "poor_gps":
        return Sample(200, 0, None, 100)
    if scenario == "stale" and t >= 2:
        return None
    return Sample(150 + 20 * t, 20)
