"""Pure, deterministic prototype heuristics. No road/lane identity is inferred."""

from math import cos, hypot, radians, sin

from app.config import Settings
from app.models.alert import Hazard
from app.services.geospatial import distance_and_bearing


def age(data: dict, now: float) -> float:
    return max(0, now - data["received_at"], now - data["observed_at"])


def heading_difference(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def velocity(data: dict, stationary_speed: float) -> tuple[float, float] | None:
    speed, heading = data["motion"]["speed_mps"], data["motion"]["heading_deg"]
    if speed <= stationary_speed:
        return 0.0, 0.0
    if heading is None:
        return None
    return speed * sin(radians(heading)), speed * cos(radians(heading))


class RiskEngine:
    def __init__(self, settings: Settings):
        self.s = settings

    def accurate(self, data: dict) -> bool:
        return data["position"]["accuracy_m"] <= self.s.hazard_max_accuracy_m

    def usable(self, data: dict, now: float) -> bool:
        return (
            self.accurate(data)
            and age(data, now) < self.s.stale_after_s
            and data["observed_at"] <= now + self.s.hazard_future_tolerance_s
        )

    def interval_valid(self, a: dict, b: dict) -> bool:
        dt = b["observed_at"] - a["observed_at"]
        return (
            self.accurate(a)
            and self.accurate(b)
            and self.s.motion_min_interval_s <= dt <= self.s.motion_max_interval_s
            and 0 <= b["received_at"] - a["received_at"] <= self.s.motion_max_interval_s
        )

    def signals(self, history: list[dict], now: float) -> dict:
        signals = {"stationary": False, "deceleration_mps2": None}
        if not history or not self.usable(history[-1], now):
            return signals
        run = []
        for frame in reversed(history):
            if (
                not self.accurate(frame)
                or frame["motion"]["speed_mps"] > self.s.stationary_speed_mps
                or (run and not self.interval_valid(frame, run[-1]))
            ):
                break
            run.append(frame)
        if len(run) >= self.s.stationary_observations:
            drift, _ = distance_and_bearing(run[-1]["position"], run[0]["position"])
            signals["stationary"] = (
                run[0]["observed_at"] - run[-1]["observed_at"] >= self.s.stationary_duration_s
                and drift <= self.s.stationary_max_drift_m
            )
        # Two consecutive strong decelerations, not one noisy speed sample.
        for a, b, c in zip(history, history[1:], history[2:]):
            if not (self.interval_valid(a, b) and self.interval_valid(b, c)):
                continue
            if not 0 <= now - c["observed_at"] < self.s.braking_hold_s:
                continue
            accelerations = [
                (y["motion"]["speed_mps"] - x["motion"]["speed_mps"])
                / (y["observed_at"] - x["observed_at"])
                for x, y in ((a, b), (b, c))
            ]
            if max(accelerations) <= -self.s.braking_deceleration_mps2:
                signals["deceleration_mps2"] = round(-max(accelerations), 3)
        return signals

    def evaluate(self, own: dict, other: dict, now: float) -> list[Hazard]:
        if not (self.usable(own, now) and self.usable(other, now)):
            return []
        if (
            own["position"]["accuracy_m"] + other["position"]["accuracy_m"]
            > self.s.hazard_max_combined_accuracy_m
            or abs(own["observed_at"] - other["observed_at"]) > self.s.hazard_max_time_offset_s
        ):
            return []
        u = velocity(own, self.s.stationary_speed_mps)
        w = velocity(other, self.s.stationary_speed_mps)
        if u is None or w is None:
            return []
        eh, oh = own["motion"]["heading_deg"], other["motion"]["heading_deg"]
        other_speed = other["motion"]["speed_mps"]
        # Opposite carriageways cannot be distinguished reliably; suppress these pairs.
        if (
            eh is not None
            and oh is not None
            and other_speed > self.s.stationary_speed_mps
            and own["motion"]["speed_mps"] > self.s.stationary_speed_mps
            and heading_difference(eh, oh) >= self.s.opposed_heading_deg
        ):
            return []
        distance, bearing = distance_and_bearing(own["position"], other["position"])
        # Align both observations to now over the bounded freshness horizon.
        r = (
            distance * sin(radians(bearing))
            + w[0] * max(0, now - other["observed_at"])
            - u[0] * max(0, now - own["observed_at"]),
            distance * cos(radians(bearing))
            + w[1] * max(0, now - other["observed_at"])
            - u[1] * max(0, now - own["observed_at"]),
        )
        v = w[0] - u[0], w[1] - u[1]
        length = hypot(*r)
        dot = r[0] * v[0] + r[1] * v[1]
        closing = -dot / length if length > 0 else 0
        signals = self.signals(other.get("history", [other]), now)
        hazards = []
        ahead = False
        if eh is not None and own["motion"]["speed_mps"] >= self.s.min_driver_speed_mps:
            along = r[0] * sin(radians(eh)) + r[1] * cos(radians(eh))
            lateral = abs(r[0] * cos(radians(eh)) - r[1] * sin(radians(eh)))
            compatible = other_speed <= self.s.stationary_speed_mps or (
                oh is not None and heading_difference(eh, oh) <= self.s.same_heading_tolerance_deg
            )
            ahead = (
                0 < along <= self.s.warning_distance_m
                and lateral <= self.s.path_half_width_m
                and compatible
            )
        if ahead and signals["stationary"]:
            hazards.append(
                Hazard(
                    kind="stationary_vehicle",
                    severity="caution",
                    distance_m=round(length, 2),
                    closing_speed_mps=round(closing, 2),
                )
            )
        if ahead and signals["deceleration_mps2"] is not None:
            hazards.append(
                Hazard(
                    kind="sudden_braking",
                    severity="caution",
                    distance_m=round(length, 2),
                    deceleration_mps2=signals["deceleration_mps2"],
                )
            )
        norm2 = v[0] ** 2 + v[1] ** 2
        if norm2 > 1e-6 and closing >= self.s.min_closing_speed_mps:
            tcpa = -dot / norm2
            dcpa = hypot(r[0] + v[0] * tcpa, r[1] + v[1] * tcpa)
            if 0 < tcpa <= self.s.collision_horizon_s and dcpa <= self.s.collision_distance_m:
                hazards.append(
                    Hazard(
                        kind="potential_collision",
                        severity="potential_hazard",
                        distance_m=round(length, 2),
                        closing_speed_mps=round(closing, 2),
                        estimated_ttc_s=round(length / closing, 2) if ahead else None,
                        time_to_closest_approach_s=round(tcpa, 2),
                        closest_approach_m=round(dcpa, 2),
                    )
                )
        return hazards
