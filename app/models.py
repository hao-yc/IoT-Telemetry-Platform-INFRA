"""Data models for telemetry readings."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field


class TelemetryIn(BaseModel):
    """A reading sent by a device."""

    device_id: str = Field(..., min_length=1, max_length=64, examples=["sensor-001"])
    temperature: float = Field(..., ge=-50, le=100, description="Degrees Celsius")
    humidity: float = Field(..., ge=0, le=100, description="Relative humidity (%)")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TelemetryOut(TelemetryIn):
    """A stored reading, as returned by the API."""

    id: int


class DeviceSummary(BaseModel):
    """Aggregated stats for one device."""

    device_id: str
    readings: int
    avg_temperature: float
    avg_humidity: float
    last_seen: datetime
