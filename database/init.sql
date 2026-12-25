CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS telemetry (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_id VARCHAR(50) NOT NULL,
    device_type VARCHAR(20) NOT NULL,
    refinery_region VARCHAR(50) NOT NULL,
    "timestamp" TIMESTAMP NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    vibration DOUBLE PRECISION NOT NULL,
    current DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_telemetry_device_timestamp
    ON telemetry (device_id, "timestamp" DESC);

INSERT INTO telemetry
    (device_id, device_type, refinery_region, "timestamp", temperature, vibration, current)
VALUES
    ('DEV_001', 'MOTOR', 'NORTH_PLANT', NOW(), 87.5, 6.2, 12.8),
    ('DEV_002', 'PUMP', 'SOUTH_PLANT', NOW(), 74.1, 3.8, 9.4)
ON CONFLICT DO NOTHING;
