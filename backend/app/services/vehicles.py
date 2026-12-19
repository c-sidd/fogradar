import time

from app.models.events import Telemetry
from app.models.session import SessionRecord
from app.repositories.redis import RedisRepository
from app.services.geospatial import distance_and_bearing
from app.services.risk_engine import RiskEngine


def observation_age(data: dict, now: float) -> float:
    return max(0, now - data["received_at"], now - data["observed_at"])


class VehicleService:
    def __init__(self, repository: RedisRepository):
        self.repository = repository
        self.settings = repository.settings
        self.risk = RiskEngine(self.settings)

    async def update(
        self, session: SessionRecord, telemetry: Telemetry, previous: dict | None
    ) -> dict:
        now = time.time()
        observed = telemetry.timestamp.timestamp()
        if telemetry.session_id != session.id:
            raise ValueError("session_mismatch")
        if abs(now - observed) > self.settings.max_clock_skew_s:
            raise ValueError("invalid_timestamp")
        if telemetry.motion.speed_mps > self.settings.max_speed_mps:
            raise ValueError("implausible_speed")
        data = telemetry.model_dump(mode="json")
        data.update(observed_at=observed, received_at=now, vehicle_type=session.vehicle_type)
        if previous:
            dt = observed - previous["observed_at"]
            if telemetry.sequence <= previous["sequence"] or dt <= 0:
                raise ValueError("out_of_order")
            distance, _ = distance_and_bearing(previous["position"], data["position"])
            margin = previous["position"]["accuracy_m"] + telemetry.position.accuracy_m
            if distance > self.settings.max_speed_mps * dt + margin:
                raise ValueError("implausible_movement")
        frame = {key: data[key] for key in ("position", "motion", "observed_at", "received_at")}
        history = previous.get("history", []) if previous else []
        data["history"] = [
            item
            for item in history
            if observed - item["observed_at"] <= self.settings.history_window_s
        ]
        data["history"] = (data["history"] + [frame])[-self.settings.history_size :]
        await self.repository.save_vehicle(session, data, now)
        return data

    async def snapshot(self, session: SessionRecord, own: dict | None) -> dict:
        now = time.time()
        snapshot = {
            "type": "vehicles.snapshot",
            "timestamp": now,
            "radius_m": session.discovery_radius_m,
            "vehicles": [],
            "connected_vehicle_count": 0,
            "awareness_status": "awaiting_location",
            "environment": session.environment,
        }
        if own is None:
            return snapshot
        age = observation_age(own, now)
        if age >= self.settings.stale_after_s:
            snapshot["awareness_status"] = "stale_location"
            return snapshot
        if own["position"]["accuracy_m"] > self.settings.max_accuracy_m:
            snapshot["awareness_status"] = "poor_gps"
            return snapshot
        snapshot["awareness_status"] = "available"
        snapshot["observer_sequence"] = own["sequence"]
        for sid, other in await self.repository.nearby(session, own["position"]):
            age = observation_age(other, now)
            if age >= self.settings.remove_after_s:
                continue
            distance, bearing = distance_and_bearing(own["position"], other["position"])
            if distance > session.discovery_radius_m:
                continue
            stale = age >= self.settings.stale_after_s
            uncertain = other["position"]["accuracy_m"] > self.settings.max_accuracy_m
            heading = own["motion"]["heading_deg"]
            hazards = self.risk.evaluate(own, other, now)
            risk_level = (
                "potential_hazard"
                if any(h.severity == "potential_hazard" for h in hazards)
                else "caution"
                if hazards
                else "unknown"
                if stale or uncertain
                else "unassessed"
            )
            snapshot["vehicles"].append(
                {
                    "id": sid,
                    "distance_m": round(distance, 2),
                    "bearing_deg": bearing,
                    "relative_bearing_deg": (bearing - heading) % 360
                    if heading is not None
                    else None,
                    "speed_mps": other["motion"]["speed_mps"],
                    "heading_deg": other["motion"]["heading_deg"],
                    "vehicle_type": other["vehicle_type"],
                    "accuracy_m": other["position"]["accuracy_m"],
                    "age_ms": round(age * 1000),
                    "stale": stale,
                    "uncertain": uncertain,
                    "risk_level": risk_level,
                    "hazards": [h.model_dump(mode="json") for h in hazards],
                }
            )
        snapshot["connected_vehicle_count"] = len(snapshot["vehicles"])
        return snapshot
