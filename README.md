# Axion Ingestion Service

[![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

A FastAPI service for receiving industrial telemetry readings and persisting them to PostgreSQL through an asynchronous `asyncpg` connection pool.

## Capabilities

- Accept telemetry payloads containing device identity, timestamp, temperature, vibration and current readings.
- Query recent telemetry records with optional device filtering and a bounded result limit.
- Expose a liveness endpoint at `GET /health`.
- Provide interactive OpenAPI documentation at `/docs`.

## Architecture

```mermaid
flowchart LR
  Device[Industrial Device] -->|POST telemetry| API[FastAPI Service]
  API -->|Validated payload| Pool[asyncpg Pool]
  Pool --> DB[(PostgreSQL)]
  Client[Operations Client] -->|GET telemetry| API
```

## API

### Liveness

```http
GET /health
```

Returns `{"status":"UP"}` when the application process is running. This endpoint is a liveness check; it does not independently prove database readiness.

### Ingest telemetry

```http
POST /api/v1/telemetry/ingest
Content-Type: application/json
```

Example request:

```json
{
  "deviceId": "DEV_001",
  "deviceType": "MOTOR",
  "refineryRegion": "NORTH_PLANT",
  "timestamp": "2026-06-10T10:15:30Z",
  "metrics": {
    "temperature": 87.5,
    "vibration": 6.2,
    "current": 12.8
  }
}
```

Successful ingestion returns HTTP `201` and a generated record identifier.

### Query telemetry

```http
GET /api/v1/telemetry?deviceId=DEV_001&limit=50
```

- `deviceId` is optional.
- `limit` defaults to 100 and is constrained to 1–1000.

## Local setup

Prerequisites: Python 3.12+ and a reachable PostgreSQL database with the required `telemetry` table.

```bash
git clone https://github.com/rahulsharma582/axion-ingestion-service.git
cd axion-ingestion-service
python -m venv .venv
```

Activate the environment:

```bash
# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install dependencies and configure the service:

```bash
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set a valid `DATABASE_URL`. The application intentionally has no built-in database credential fallback. Set `CORS_ORIGINS` to a comma-separated list of trusted browser origins.

Start the API:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000/docs` for Swagger UI.

## Docker

Build the image:

```bash
docker build -t axion-ingestion-service:local .
```

Run it with a database connection injected at runtime:

```bash
docker run --rm -p 8000:8000 \
  -e DATABASE_URL="postgresql://<user>:<password>@<host>:5432/<database>" \
  -e CORS_ORIGINS="http://localhost:3000" \
  axion-ingestion-service:local
```

Do not put real credentials in Dockerfiles, image layers, command history or Git. Use a secret manager or protected runtime environment variables in shared environments.

## Configuration

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `CORS_ORIGINS` | No | Comma-separated allowed browser origins; defaults to local development origins |

The `.env.example` file contains placeholders only. Copy it to `.env` locally; `.env` is excluded from Git and Docker build context.

## Project structure

```text
.
├── main.py           # FastAPI routes and application lifespan
├── config.py         # Environment-based settings
├── database.py       # asyncpg pool and query helpers
├── models.py         # Pydantic request/response schemas
├── requirements.txt  # Python dependencies
├── Dockerfile
├── .dockerignore
├── .env.example
└── README.md
```

## Security notes

- Database credentials are supplied at runtime; never commit populated environment files.
- API error responses return generic messages; detailed exceptions remain in application logs.
- CORS is restricted to configured origins rather than a wildcard.
- Rotate any credential that may have been used before the hard-coded sample fallback was removed.
- Use TLS to PostgreSQL and a least-privilege database account in shared environments.

## Current scope

This repository contains the API and Docker packaging. Database schema provisioning, authentication/authorization, rate limiting, integration tests and production deployment are separate work items and should be completed before exposing the service publicly.

## AKS deployment gate

The GitHub Actions workflow builds and scans the container image. The AKS deployment job is disabled by default. To enable it, configure repository variable `AXION_AKS_DEPLOY_ENABLED=true`, set the OIDC federated identity secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`, and grant the identity only the required AKS deployment permissions. Ensure the target namespace and deployment exist and that AKS can pull the GHCR image (public package or a managed image-pull credential) before enabling deployment.
