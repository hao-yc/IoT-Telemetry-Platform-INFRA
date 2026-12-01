import pytest
from fastapi.testclient import TestClient

from app.main import app, storage

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_storage():
    storage.clear()
    yield
    storage.clear()


def post(device_id="sensor-001", temperature=21.5, humidity=55.0):
    return client.post(
        "/telemetry",
        json={"device_id": device_id, "temperature": temperature, "humidity": humidity},
    )


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ingest_returns_201_and_id():
    response = post()
    assert response.status_code == 201
    assert response.json()["id"] == 1


def test_invalid_reading_rejected():
    assert post(temperature=500).status_code == 422
    assert post(humidity=-1).status_code == 422
    assert post(device_id="").status_code == 422


def test_list_devices():
    post("sensor-002")
    post("sensor-001")
    assert client.get("/devices").json() == ["sensor-001", "sensor-002"]


def test_device_telemetry_and_limit():
    for _ in range(5):
        post()
    response = client.get("/devices/sensor-001/telemetry", params={"limit": 3})
    assert response.status_code == 200
    assert len(response.json()) == 3


def test_unknown_device_returns_404():
    assert client.get("/devices/nope/telemetry").status_code == 404
    assert client.get("/devices/nope/summary").status_code == 404


def test_summary_averages():
    post(temperature=20, humidity=50)
    post(temperature=22, humidity=60)
    summary = client.get("/devices/sensor-001/summary").json()
    assert summary["readings"] == 2
    assert summary["avg_temperature"] == 21.0
    assert summary["avg_humidity"] == 55.0
