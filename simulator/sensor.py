"""IoT sensor simulator.

Generates realistic temperature/humidity readings for N devices and sends
them to the API over HTTP. In a later step it will publish over MQTT (mTLS)
to AWS IoT Core instead.

Usage:
    python -m simulator.sensor --devices 3 --interval 2
Environment:
    API_URL  (default http://localhost:8000)
"""

import argparse
import logging
import math
import os
import random
import time
from datetime import UTC, datetime

import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("simulator")


def generate_reading(device_id: str, t: float, rng: random.Random) -> dict:
    """Daily-cycle temperature plus noise; humidity inversely related."""
    base_temp = 20 + 5 * math.sin(2 * math.pi * (t % 86400) / 86400)
    temperature = round(base_temp + rng.gauss(0, 0.5), 2)
    humidity = round(min(100, max(0, 60 - (temperature - 20) * 2 + rng.gauss(0, 2))), 2)
    return {
        "device_id": device_id,
        "temperature": temperature,
        "humidity": humidity,
        "timestamp": datetime.now(UTC).isoformat(),
    }


def send_with_retry(client: httpx.Client, url: str, payload: dict, max_retries: int = 5) -> bool:
    """POST with exponential backoff, so readings survive short API outages."""
    for attempt in range(max_retries):
        try:
            response = client.post(url, json=payload, timeout=5)
            response.raise_for_status()
            return True
        except httpx.HTTPError as exc:
            wait = min(2**attempt, 30)
            log.warning("Send failed (%s), retrying in %ss", exc, wait)
            time.sleep(wait)
    log.error("Giving up on reading from %s", payload["device_id"])
    return False


def run(devices: int, interval: float, iterations: int | None, api_url: str) -> None:
    rng = random.Random()
    device_ids = [f"sensor-{i:03d}" for i in range(1, devices + 1)]
    url = f"{api_url.rstrip('/')}/telemetry"
    log.info("Simulating %d devices -> %s", devices, url)

    with httpx.Client() as client:
        count = 0
        while iterations is None or count < iterations:
            for device_id in device_ids:
                reading = generate_reading(device_id, time.time(), rng)
                if send_with_retry(client, url, reading):
                    log.info("Sent %s", reading)
            count += 1
            time.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="IoT sensor simulator")
    parser.add_argument("--devices", type=int, default=3)
    parser.add_argument("--interval", type=float, default=5.0, help="Seconds between rounds")
    parser.add_argument("--iterations", type=int, default=None, help="Stop after N rounds")
    args = parser.parse_args()
    run(args.devices, args.interval, args.iterations, os.getenv("API_URL", "http://localhost:8000"))


if __name__ == "__main__":
    main()
