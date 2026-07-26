-- CogniTwin-Omega PostgreSQL Database Schema
-- Supports raw log ingest, Adaptive Context Mechanism (ACM) living store, 
-- Digital Twin baselines, Community of Interest (COI) clusters, 
-- Spatio-Temporal Graph Snapshots, and Threat Alerts with SHAP explanations.

-- Try enabling TimescaleDB extension if available locally
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TimescaleDB extension not installed/available. Using standard PostgreSQL tables.';
END $$;

-- 1. Raw Telemetry Events Table (24-Feature Log, Append-Only)
CREATE TABLE IF NOT EXISTS events (
    event_id BIGSERIAL,
    event_timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source_node_id VARCHAR(128) NOT NULL,
    target_node_id VARCHAR(128) NOT NULL,
    hr_role_cluster VARCHAR(64),
    device_fingerprint VARCHAR(256),
    network_latency_ms DOUBLE PRECISION,
    geo_distance_km DOUBLE PRECISION,
    bytes_transferred BIGINT,
    dwell_time_ms DOUBLE PRECISION,
    ui_network_delta_ms DOUBLE PRECISION,
    typing_cadence_variance DOUBLE PRECISION,
    active_jira_ticket BOOLEAN DEFAULT FALSE,
    days_to_quarter_end INT,
    attack_type TEXT DEFAULT 'NORMAL',
    auth_method TEXT DEFAULT 'password',
    auth_success BOOLEAN DEFAULT TRUE,
    entity_type TEXT DEFAULT 'user',
    PRIMARY KEY (event_id, event_timestamp)
);

-- Indexes for events table
CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events (event_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_events_source_node ON events (source_node_id);
CREATE INDEX IF NOT EXISTS idx_events_target_node ON events (target_node_id);

-- Convert events to TimescaleDB hypertable if available
DO $$
BEGIN
    PERFORM create_hypertable('events', 'event_timestamp', if_not_exists => TRUE, migrate_data => TRUE);
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TimescaleDB hypertable creation skipped for events table.';
END $$;


-- 2. Living ACM Store (Adaptive Context Mechanism)
CREATE TABLE IF NOT EXISTS acm_cells (
    id SERIAL PRIMARY KEY,
    subject_id VARCHAR(128) NOT NULL,
    object_id VARCHAR(128) NOT NULL,
    mu_freq DOUBLE PRECISION DEFAULT 0.0,
    sigma_freq DOUBLE PRECISION DEFAULT 1.0,
    mu_time DOUBLE PRECISION DEFAULT 0.0,
    sigma_time DOUBLE PRECISION DEFAULT 1.0,
    last_updated TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_acm_subject_object UNIQUE (subject_id, object_id)
);

CREATE INDEX IF NOT EXISTS idx_acm_subject_object ON acm_cells (subject_id, object_id);


-- 3. Digital Twin Baselines Store
CREATE TABLE IF NOT EXISTS twin_baselines (
    id SERIAL PRIMARY KEY,
    subject_id VARCHAR(128) NOT NULL,
    feature_vector JSONB NOT NULL,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_twin_baselines_subject ON twin_baselines (subject_id);
CREATE INDEX IF NOT EXISTS idx_twin_baselines_window ON twin_baselines (window_start, window_end);


-- 4. Community of Interest (COI) Clusters Mapping
CREATE TABLE IF NOT EXISTS coi_clusters (
    id SERIAL PRIMARY KEY,
    subject_id VARCHAR(128),
    object_id VARCHAR(128),
    cluster_id INT NOT NULL,
    outlier_score DOUBLE PRECISION DEFAULT 0.0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_coi_clusters_ids ON coi_clusters (subject_id, object_id);
CREATE INDEX IF NOT EXISTS idx_coi_cluster_id ON coi_clusters (cluster_id);


-- 5. Graph Snapshots Table
CREATE TABLE IF NOT EXISTS graph_snapshots (
    snapshot_id SERIAL PRIMARY KEY,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    node_count INT NOT NULL,
    edge_count INT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_graph_snapshots_window ON graph_snapshots (window_start, window_end);


-- 6. Threat Alerts & Explainability Store
CREATE TABLE IF NOT EXISTS alerts (
    alert_id BIGSERIAL,
    event_id BIGINT,
    y_hat DOUBLE PRECISION NOT NULL,
    s1 DOUBLE PRECISION,
    s2 DOUBLE PRECISION,
    gate_decision VARCHAR(64) NOT NULL,
    shap_json JSONB,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (alert_id, timestamp)
);

CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts (timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_event_id ON alerts (event_id);

-- Convert alerts to TimescaleDB hypertable if available
DO $$
BEGIN
    PERFORM create_hypertable('alerts', 'timestamp', if_not_exists => TRUE, migrate_data => TRUE);
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'TimescaleDB hypertable creation skipped for alerts table.';
END $$;
