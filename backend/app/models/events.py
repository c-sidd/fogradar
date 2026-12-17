from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter

from app.models.session import Radius


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SessionStart(Message):
    type: Literal["session.start"]
    session_id: str = Field(min_length=32, max_length=32)
    token: str = Field(min_length=1, max_length=128)


class Position(Message):
    # Redis GEO's supported latitude bounds, not the full geographic poles.
    latitude: float = Field(ge=-85.05112878, le=85.05112878)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float = Field(ge=0, le=10000)


class Motion(Message):
    speed_mps: float = Field(ge=0, le=150)
    heading_deg: float | None = Field(default=None, ge=0, lt=360)


class Telemetry(Message):
    type: Literal["telemetry.update"]
    session_id: str = Field(min_length=32, max_length=32)
    sequence: int = Field(ge=0, strict=True)
    timestamp: AwareDatetime
    position: Position
    motion: Motion


class ConfigUpdate(Message):
    type: Literal["config.update"]
    discovery_radius_m: Radius


class Ping(Message):
    type: Literal["heartbeat.ping"]


class End(Message):
    type: Literal["session.end"]


ClientEvent = TypeAdapter(
    Annotated[Telemetry | ConfigUpdate | Ping | End, Field(discriminator="type")]
)
