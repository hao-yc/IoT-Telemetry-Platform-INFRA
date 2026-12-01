"""Telemetry API.

Receives readings from IoT devices and exposes them for querying.
Run locally with:  uvicorn app.main:app --reload
"""

from fastapi import FastAPI, HTTPException, Query

from app.models import DeviceSummary, TelemetryIn, TelemetryOut
from app.storage import InMemoryStorage

app = FastAPI(title="IoT Telemetry API", version="0.1.0")
storage = InMemoryStorage()


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe used by Docker / load balancers."""
    return {"status": "ok"}


@app.post("/telemetry", response_model=TelemetryOut, status_code=201)
def ingest(reading: TelemetryIn) -> TelemetryOut:
    return storage.save(reading)


@app.get("/devices", response_model=list[str])
def list_devices() -> list[str]:
    return storage.list_devices()


@app.get("/devices/{device_id}/telemetry", response_model=list[TelemetryOut])
def device_telemetry(
    device_id: str, limit: int = Query(100, ge=1, le=1000)
) -> list[TelemetryOut]:
    readings = storage.get_readings(device_id, limit)
    if not readings:
        raise HTTPException(status_code=404, detail="Device not found")
    return readings


@app.get("/devices/{device_id}/summary", response_model=DeviceSummary)
def device_summary(device_id: str) -> DeviceSummary:
    summary = storage.summary(device_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return summary
