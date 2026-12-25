# Axion Industrial Telemetry Ingestion Platform

A containerized three-tier industrial telemetry reference stack: operations UI, FastAPI ingestion/query API and PostgreSQL persistence. The API accepts device readings and provides recent telemetry queries.

## Architecture

```mermaid
flowchart LR
  Browser[Operations Browser :8081] --> UI[NGINX static UI]
  UI -->|/api/* reverse proxy| API[FastAPI :8000]
  API -->|asyncpg| DB[(PostgreSQL 16)]
  DB --> VOL[(Persistent volume)]
```

## Three-tier deployment

- **Presentation:** static operations dashboard served by NGINX; reads telemetry through same-origin API proxy.
- **Application:** existing FastAPI service with ingestion and query endpoints.
- **Data:** PostgreSQL schema and index initialized by `database/init.sql`; data persists in a named volume.

## Run with Docker Compose

Requirements: Docker Engine/Desktop with Docker Compose plugin.

```bash
cp .env.example .env
# Set a unique strong local POSTGRES_PASSWORD in .env.
docker compose config
docker compose up --build -d
docker compose ps
```

Open **http://localhost:8081**. The dashboard displays records stored in PostgreSQL. API documentation is available at **http://localhost:8081/docs** only if the NGINX proxy is configured to forward the docs path; otherwise use the API container's internal endpoint or temporarily publish port 8000 for local debugging.

## API contract

- `GET /health` — application liveness.
- `GET /api/v1/telemetry?limit=50` — recent records; optional `deviceId` filter.
- `POST /api/v1/telemetry/ingest` — validate and persist telemetry payload.

Example ingestion payload:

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

## Operations

```bash
docker compose logs -f operations-ui api database
docker compose exec database pg_isready -U axion_app -d axion
docker compose down
```

Remove persistent local database data only when intentionally resetting the lab:

```bash
docker compose down --volumes
```

## Configuration and security

- Copy `.env.example` to an untracked `.env` and set a unique local database password.
- Database and API ports are not published to the host by default.
- The UI is exposed on the configurable `FRONTEND_PORT` (default 8081).
- The database is on a private Compose network with a persistent volume.
- Use Key Vault/managed identity, TLS, least-privilege DB roles, image scanning and backups for a shared Azure deployment.
- Never commit populated `.env` files, credentials or database dumps.

## CI

GitHub Actions validates Python syntax, Compose configuration and builds the API/UI images on push and pull request. A passing workflow run is required before claiming the stack has been CI-verified.

## Cloud deployment boundary

This repository now includes a local three-tier Docker Compose deployment reference. The existing Kubernetes manifests are separate deployment assets; this change does not provision AKS, Azure Database or any cloud resource.
