from typing import Literal

from pydantic import BaseModel, ConfigDict

VehicleType = Literal["car", "motorcycle", "truck", "bus", "other"]
Environment = Literal["live", "simulation"]
Radius = Literal[500, 1000]


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vehicle_type: VehicleType = "car"
    discovery_radius_m: Radius = 500
    environment: Environment = "live"


class SessionRecord(SessionCreate):
    id: str
    token_hash: str
    expires_at: float


class SessionCreated(BaseModel):
    session_id: str
    token: str
    expires_at: float
    websocket_path: str = "/ws/v1/vehicles"
