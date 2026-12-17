from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FOGRADAR_", env_file=".env", extra="ignore")
    metrics_file: str | None = None
    metrics_service: str = Field(default="FogRadar", pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    metrics_interval_s: int = Field(default=60, ge=1, le=300)
    allowed_ws_origins: list[str] = []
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
    # Prototype heuristics, not certified automotive thresholds.
    hazard_max_accuracy_m: float = Field(default=15, gt=0)
    hazard_max_combined_accuracy_m: float = Field(default=20, gt=0)
    hazard_max_time_offset_s: float = Field(default=1.5, gt=0)
    hazard_future_tolerance_s: float = Field(default=0.5, ge=0)
    history_size: int = Field(default=8, ge=3, le=30)
    history_window_s: float = Field(default=8, ge=3)
    motion_min_interval_s: float = Field(default=0.5, gt=0)
    motion_max_interval_s: float = Field(default=2.5, gt=0)
    stationary_speed_mps: float = Field(default=0.5, ge=0)
    stationary_max_drift_m: float = Field(default=10, gt=0)
    stationary_duration_s: float = Field(default=2, gt=0)
    stationary_observations: int = Field(default=3, ge=3, le=30)
    braking_deceleration_mps2: float = Field(default=3, gt=0)
    braking_hold_s: float = Field(default=3, gt=0)
    warning_distance_m: float = Field(default=300, gt=0)
    path_half_width_m: float = Field(default=12, gt=0)
    same_heading_tolerance_deg: float = Field(default=35, gt=0, le=90)
    opposed_heading_deg: float = Field(default=120, ge=90, le=180)
    min_driver_speed_mps: float = Field(default=2, gt=0)
    min_closing_speed_mps: float = Field(default=1, gt=0)
    collision_horizon_s: float = Field(default=8, gt=0)
    collision_distance_m: float = Field(default=8, gt=0)
    alert_cooldown_s: float = Field(default=10, gt=0)
    simulation_only: bool = False
    allow_simulation: bool = False
    max_connections: int = Field(default=250, ge=1)
    session_creations_per_minute: int = Field(default=20, ge=1)

    @model_validator(mode="after")
    def validate_freshness(self):
        if self.remove_after_s <= self.stale_after_s:
            raise ValueError("remove_after_s must exceed stale_after_s")
        if self.motion_min_interval_s >= self.motion_max_interval_s:
            raise ValueError("motion interval bounds are inconsistent")
        if self.stationary_observations > self.history_size:
            raise ValueError("stationary confirmation exceeds retained history")
        return self
