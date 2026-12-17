from typing import Literal

from pydantic import BaseModel

HazardKind = Literal["stationary_vehicle", "sudden_braking", "potential_collision"]


class Hazard(BaseModel):
    kind: HazardKind
    severity: Literal["caution", "potential_hazard"]
    distance_m: float
    closing_speed_mps: float | None = None
    estimated_ttc_s: float | None = None
    time_to_closest_approach_s: float | None = None
    closest_approach_m: float | None = None
    deceleration_mps2: float | None = None
