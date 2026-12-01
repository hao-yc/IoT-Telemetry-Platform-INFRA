import random
from unittest.mock import MagicMock, patch

import httpx

from simulator.sensor import generate_reading, send_with_retry


def test_generated_reading_is_valid():
    rng = random.Random(42)
    for t in range(0, 86400, 3600):
        r = generate_reading("sensor-001", t, rng)
        assert r["device_id"] == "sensor-001"
        assert -50 <= r["temperature"] <= 100
        assert 0 <= r["humidity"] <= 100


@patch("simulator.sensor.time.sleep")
def test_retry_then_success(mock_sleep):
    client = MagicMock()
    ok = MagicMock()
    client.post.side_effect = [httpx.ConnectError("down"), ok]
    assert send_with_retry(client, "http://x/telemetry", {"device_id": "s"}) is True
    assert client.post.call_count == 2
    mock_sleep.assert_called_once_with(1)  # first backoff = 2**0


@patch("simulator.sensor.time.sleep")
def test_gives_up_after_max_retries(mock_sleep):
    client = MagicMock()
    client.post.side_effect = httpx.ConnectError("down")
    assert send_with_retry(client, "http://x/telemetry", {"device_id": "s"}, max_retries=3) is False
    assert client.post.call_count == 3
