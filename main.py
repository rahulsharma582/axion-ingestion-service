"""
Axion Ingestion Service
=======================
FastAPI service that ingests industrial telemetry and stores it in PostgreSQL.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import connect_db, disconnect_db, insert_telemetry, fetch_telemetry
from models import TelemetryPayload, TelemetryRecord, TelemetryResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger("axion-ingestion")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create and close the PostgreSQL connection pool."""
    if not settings.DATABASE_URL:
        raise RuntimeError("DATABASE_URL must be provided through the environment.")

    # Never log the connection string: it can contain database credentials.
    logger.info("Connecting to configured PostgreSQL endpoint")
    await connect_db()
    logger.info("PostgreSQL connection pool established")
    try:
        yield
    finally:
        logger.info("Closing PostgreSQL connection pool")
        await disconnect_db()


app = FastAPI(
    title="Axion Ingestion Service",
    description="Receives industrial telemetry readings and persists them to PostgreSQL.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health", tags=["Health"])
async def health_check():
    """Liveness endpoint for container and orchestrator probes."""
    return {"status": "UP"}


@app.get(
    "/api/v1/devices",
    response_model=list[TelemetryRecord],
    response_model_by_alias=False,
    tags=["Devices"],
    summary="Get the latest telemetry reading for each device",
)
async def list_devices():
    """Return one latest telemetry record per device for the dashboard."""
    try:
        rows = await fetch_telemetry(limit=1000)
        latest_by_device = {}
        # fetch_telemetry orders by timestamp descending, so the first row
        # encountered for each device is its latest reading.
        for row in rows:
            latest_by_device.setdefault(row["device_id"], row)

        return [
            TelemetryRecord(
                id=str(row["id"]),
                device_id=row["device_id"],
                device_type=row["device_type"],
                refinery_region=row["refinery_region"],
                timestamp=row["timestamp"],
                temperature=row["temperature"],
                vibration=row["vibration"],
                current=row["current"],
                created_at=row["created_at"],
            )
            for row in latest_by_device.values()
        ]
    except Exception:
        logger.exception("Failed to list devices")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve device telemetry.",
        ) from None


@app.get(
    "/api/v1/telemetry",
    response_model=list[TelemetryRecord],
    response_model_by_alias=False,
    tags=["Telemetry"],
    summary="Get recent telemetry records",
    description="Returns recent telemetry records, optionally filtered by deviceId.",
)
async def get_telemetry(
    deviceId: str | None = Query(None, description="Filter by device ID"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum records to return"),
):
    """Fetch recent telemetry records ordered by timestamp descending."""
    try:
        rows = await fetch_telemetry(device_id=deviceId, limit=limit)
        return [
            TelemetryRecord(
                id=str(row["id"]),
                device_id=row["device_id"],
                device_type=row["device_type"],
                refinery_region=row["refinery_region"],
                timestamp=row["timestamp"],
                temperature=row["temperature"],
                vibration=row["vibration"],
                current=row["current"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
    except Exception:
        logger.exception("Failed to fetch telemetry")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve telemetry data.",
        ) from None


@app.post(
    "/api/v1/telemetry/ingest",
    response_model=TelemetryResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Telemetry"],
    summary="Ingest telemetry data",
    description="Validates a device telemetry payload and stores it in PostgreSQL.",
)
async def ingest_telemetry(payload: TelemetryPayload):
    """Validate and persist a telemetry payload."""
    try:
        record_id = await insert_telemetry(
            device_id=payload.deviceId,
            device_type=payload.deviceType,
            refinery_region=payload.refineryRegion,
            timestamp=payload.timestamp,
            temperature=payload.metrics.temperature,
            vibration=payload.metrics.vibration,
            current=payload.metrics.current,
        )
        logger.info(
            "Ingested telemetry | id=%s device=%s type=%s region=%s",
            record_id,
            payload.deviceId,
            payload.deviceType,
            payload.refineryRegion,
        )
        return TelemetryResponse(
            status="accepted",
            id=record_id,
            message="Telemetry data ingested successfully",
        )
    except Exception:
        logger.exception("Failed to ingest telemetry")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to store telemetry data.",
        ) from None
