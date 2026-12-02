CREATE TABLE IF NOT EXISTS measurements (
    measurement_id VARCHAR(64) PRIMARY KEY,
    sensor_id TEXT NOT NULL,
    sensor_type TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    unit TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    measured_at TIMESTAMPTZ NOT NULL,
    processed_data JSONB NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sensor_history
ON measurements (sensor_id, measured_at DESC);
