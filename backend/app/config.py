from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FOGRADAR_", env_file=".env", extra="ignore")
    redis_url: str = "redis://localhost:6379/0"
    namespace: str = Field(default="fogradar", pattern=r"^[a-zA-Z0-9_-]+$")
    session_ttl_s: int = Field(default=3600, ge=30, le=86400)
    stale_after_s: float = Field(default=3, gt=0)
    remove_after_s: int = Field(default=10, ge=2)
    snapshot_interval_s: float = Field(default=1, ge=0.05)
    handshake_timeout_s: float = Field(default=5, gt=0)
    idle_timeout_s: float = Field(default=15, gt=0)
    max_message_bytes: int = Field(default=4096, ge=512, le=65536)
    max_messages_per_second: int = Field(default=5, ge=1, le=100)
    max_accuracy_m: float = Field(default=50, gt=0)
    max_speed_mps: float = Field(default=70, gt=0)
    max_clock_skew_s: float = Field(default=5, gt=0)
    allow_simulation: bool = False
    max_connections: int = Field(default=250, ge=1)
    session_creations_per_minute: int = Field(default=20, ge=1)

    @model_validator(mode="after")
    def validate_freshness(self):
        if self.remove_after_s <= self.stale_after_s:
            raise ValueError("remove_after_s must exceed stale_after_s")
        return self
