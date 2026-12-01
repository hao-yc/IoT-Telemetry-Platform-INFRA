# IoT Telemetry Platform on AWS

End-to-end IoT telemetry platform: simulated sensors send temperature/humidity
readings to an API, built with a DevOps workflow (containers, CI/CD and —
in the next steps — infrastructure as code on AWS).

> Status: **v0.1 — application + tests + Docker + CI.**
> Next: Terraform (AWS IoT Core, Lambda, DynamoDB, IAM) and CloudWatch monitoring.

## Architecture (current)

```
┌──────────────────┐   HTTP POST /telemetry   ┌──────────────────┐
│ Sensor simulator │ ───────────────────────▶ │  FastAPI service │
│ (N devices,      │   retries + exp. backoff │  (in-memory      │
│  Python)         │                          │   storage)       │
└──────────────────┘                          └──────────────────┘
```

**Target architecture (roadmap):**

```
Simulator ──MQTT/mTLS──▶ AWS IoT Core ──IoT Rule──▶ Lambda ──▶ DynamoDB
                                                       │
                                                  CloudWatch (logs, dashboard, alarms)
All infrastructure provisioned with Terraform, deployed via GitHub Actions.
```

## Tech stack

| Area | Tools |
|---|---|
| Application | Python 3.12, FastAPI, Pydantic, httpx |
| Testing & quality | pytest, ruff |
| Containers | Docker (multi-stage, non-root), Docker Compose |
| CI/CD | GitHub Actions (lint, tests, image build, smoke test) |
| Cloud (next) | AWS IoT Core, Lambda, DynamoDB, IAM, CloudWatch |
| IaC (next) | Terraform |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

# API
uvicorn app.main:app --reload          # http://localhost:8000/docs

# Simulator (another terminal)
python -m simulator.sensor --devices 3 --interval 2
```

## Run with Docker

```bash
docker compose up --build
# API docs: http://localhost:8000/docs
```

## Tests

```bash
ruff check .
pytest
```

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Liveness probe |
| POST | `/telemetry` | Ingest a reading |
| GET | `/devices` | List devices |
| GET | `/devices/{id}/telemetry?limit=N` | Latest readings for a device |
| GET | `/devices/{id}/summary` | Average temperature/humidity, last seen |

## CI pipeline

On every push / pull request:

1. **Lint** with ruff
2. **Unit tests** with pytest
3. **Build** the Docker image
4. **Smoke test**: run the container and check `/health`

## Design decisions

- **Storage behind an interface** (`app/storage.py`): in-memory now, DynamoDB later
  without changing the API code.
- **Retries with exponential backoff** in the simulator so readings survive short outages.
- **Multi-stage Dockerfile, non-root user and healthcheck**: smaller and safer image.
- **Input validation** with Pydantic (value ranges for temperature/humidity).

## Roadmap

- [x] API, simulator, tests, Docker, CI
- [ ] Terraform: AWS IoT Core, IoT Rule, Lambda, DynamoDB, least-privilege IAM
- [ ] Simulator publishing over MQTT with X.509 certificates (mTLS)
- [ ] CD: `terraform plan` on PRs, `apply` on merge to `main`
- [ ] CloudWatch: logs, dashboard, "no data received" alarm, billing alert
- [ ] (Optional) Kubernetes deployment with Helm + Prometheus/Grafana
