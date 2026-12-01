"""Storage layer.

For now readings are kept in memory. In a later step this class will be
swapped for a DynamoDB-backed implementation with the same interface, so
the API code does not need to change.
"""

from collections import defaultdict
from threading import Lock

from app.models import DeviceSummary, TelemetryIn, TelemetryOut


class InMemoryStorage:
    def __init__(self) -> None:
        self._readings: dict[str, list[TelemetryOut]] = defaultdict(list)
        self._next_id = 1
        self._lock = Lock()

    def save(self, reading: TelemetryIn) -> TelemetryOut:
        with self._lock:
            stored = TelemetryOut(id=self._next_id, **reading.model_dump())
            self._readings[reading.device_id].append(stored)
            self._next_id += 1
        return stored

    def list_devices(self) -> list[str]:
        return sorted(self._readings.keys())

    def get_readings(self, device_id: str, limit: int = 100) -> list[TelemetryOut]:
        return self._readings.get(device_id, [])[-limit:]

    def summary(self, device_id: str) -> DeviceSummary | None:
        readings = self._readings.get(device_id)
        if not readings:
            return None
        n = len(readings)
        return DeviceSummary(
            device_id=device_id,
            readings=n,
            avg_temperature=round(sum(r.temperature for r in readings) / n, 2),
            avg_humidity=round(sum(r.humidity for r in readings) / n, 2),
            last_seen=max(r.timestamp for r in readings),
        )

    def clear(self) -> None:
        with self._lock:
            self._readings.clear()
            self._next_id = 1
