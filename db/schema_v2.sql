-- Vajra-OT Production Database Schema v2.0 (Task 19)
-- Target: PostgreSQL 14+ with TimescaleDB support
-- Database: vajra_ot

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- 1. Scan Sessions
CREATE TABLE IF NOT EXISTS scan_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(64) UNIQUE NOT NULL,
    scan_type VARCHAR(32) NOT NULL DEFAULT 'passive', -- passive, active, hybrid
    operator VARCHAR(64) DEFAULT 'operator',
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    status VARCHAR(32) NOT NULL DEFAULT 'IN_PROGRESS', -- IN_PROGRESS, COMPLETED, FAILED
    total_assets INTEGER DEFAULT 0,
    total_findings INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb
);

-- 2. Assets Inventory
CREATE TABLE IF NOT EXISTS assets (
    id VARCHAR(64) PRIMARY KEY, -- internal identifier (e.g., asset-001)
    ip INET NOT NULL,
    mac MACADDR,
    hostname VARCHAR(128),
    vendor VARCHAR(64),
    model VARCHAR(128),
    firmware_version VARCHAR(64),
    device_type VARCHAR(64),
    functional_role VARCHAR(64),
    criticality VARCHAR(16) NOT NULL DEFAULT 'Medium', -- Critical, High, Medium, Low
    purdue_level VARCHAR(32) DEFAULT 'Level1_Control',
    status VARCHAR(16) NOT NULL DEFAULT 'active', -- active, inactive, offline
    first_seen TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_assets_ip ON assets(ip);
CREATE INDEX IF NOT EXISTS idx_assets_criticality ON assets(criticality);
CREATE INDEX IF NOT EXISTS idx_assets_role ON assets(functional_role);

-- 3. Network Interfaces (multi-homed devices/VLANs)
CREATE TABLE IF NOT EXISTS interfaces (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id VARCHAR(64) REFERENCES assets(id) ON DELETE CASCADE,
    interface_name VARCHAR(32),
    ip INET,
    subnet CIDR,
    mac MACADDR,
    is_management BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Protocol Details per Asset
CREATE TABLE IF NOT EXISTS protocols (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id VARCHAR(64) REFERENCES assets(id) ON DELETE CASCADE,
    protocol_name VARCHAR(32) NOT NULL, -- Modbus TCP, S7Comm, OPC UA, etc.
    port INTEGER NOT NULL,
    transport VARCHAR(8) DEFAULT 'TCP',
    service_banner TEXT,
    is_cleartext BOOLEAN DEFAULT TRUE,
    is_authenticated BOOLEAN DEFAULT FALSE,
    last_detected TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_asset_proto_port UNIQUE (asset_id, protocol_name, port)
);

-- 5. Findings & Vulnerabilities
CREATE TABLE IF NOT EXISTS findings (
    finding_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(64) REFERENCES scan_sessions(session_id) ON DELETE SET NULL,
    asset_id VARCHAR(64) REFERENCES assets(id) ON DELETE CASCADE,
    finding_type VARCHAR(64) NOT NULL, -- default_credentials, missing_authentication, etc.
    title VARCHAR(256) NOT NULL,
    description TEXT,
    severity VARCHAR(16) NOT NULL, -- Critical, High, Medium, Low
    base_severity VARCHAR(16),
    asset_criticality VARCHAR(16),
    cvss_score NUMERIC(3, 1),
    cve_id VARCHAR(32),
    priority_rank INTEGER,
    priority_score NUMERIC(8, 2),
    estimated_fix_hours NUMERIC(6, 2),
    estimated_financial_loss_usd NUMERIC(12, 2),
    evidence JSONB DEFAULT '{}'::jsonb,
    compliance_mappings JSONB DEFAULT '{}'::jsonb,
    remediation_action TEXT,
    remediation_steps JSONB DEFAULT '[]'::jsonb,
    status VARCHAR(32) DEFAULT 'OPEN', -- OPEN, ACKNOWLEDGED, RESOLVED, SUPPRESSED
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_findings_asset_id ON findings(asset_id);
CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity);
CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status);

-- 6. Audit Trail with Explainability (Task 43 & 48)
CREATE TABLE IF NOT EXISTS audit_log (
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    session_id VARCHAR(64),
    event_type VARCHAR(64) NOT NULL, -- RISK_RECALCULATED, COMPLIANCE_DELTA, SCAN_STARTED, OPERATOR_APPROVAL
    agent_name VARCHAR(64) NOT NULL,
    actor VARCHAR(64) DEFAULT 'system',
    target_asset_id VARCHAR(64),
    previous_state JSONB,
    new_state JSONB,
    explainability_trace TEXT,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_log_event_type ON audit_log(event_type);

-- 7. OT Traffic Telemetry & Baseline Metrics (Task 76 - Timescale Hypertable)
CREATE TABLE IF NOT EXISTS traffic_telemetry (
    time TIMESTAMPTZ NOT NULL,
    asset_id VARCHAR(64) REFERENCES assets(id) ON DELETE CASCADE,
    peer_ip INET NOT NULL,
    protocol VARCHAR(32) NOT NULL,
    port INTEGER NOT NULL,
    function_code INTEGER,
    packet_count BIGINT DEFAULT 1,
    bytes_count BIGINT DEFAULT 0,
    is_write_operation BOOLEAN DEFAULT FALSE,
    is_anomaly BOOLEAN DEFAULT FALSE,
    anomaly_score NUMERIC(6, 3) DEFAULT 0.0
);

-- Convert to TimescaleDB Hypertable
SELECT create_hypertable('traffic_telemetry', 'time', if_not_exists => TRUE);

CREATE INDEX IF NOT EXISTS idx_telemetry_asset_time ON traffic_telemetry (asset_id, time DESC);
