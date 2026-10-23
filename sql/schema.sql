-- ============================================================
-- CyberWatch DuckDB Schema
-- Analytical warehouse for network intrusion detection events
-- ============================================================

-- -------------------------------------------------------
-- Dimension: Attack Types
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_attack_types (
    attack_id       INTEGER PRIMARY KEY,
    label           VARCHAR NOT NULL,
    category        VARCHAR NOT NULL,        -- e.g. DoS, Port Scan, Brute Force
    is_malicious    BOOLEAN NOT NULL DEFAULT TRUE,
    severity        VARCHAR,                  -- LOW / MEDIUM / HIGH / CRITICAL
    description     VARCHAR,
    created_at      TIMESTAMP DEFAULT current_timestamp
);

-- Seed benign
INSERT OR IGNORE INTO dim_attack_types (attack_id, label, category, is_malicious, severity, description)
VALUES
    (0,  'BENIGN',              'Normal',       FALSE, 'LOW',      'Normal background traffic'),
    (1,  'DoS Hulk',            'DoS',          TRUE,  'HIGH',     'HTTP flood via Hulk tool'),
    (2,  'PortScan',            'Reconnaissance',TRUE, 'MEDIUM',   'Port scanning activity'),
    (3,  'DDoS',                'DDoS',         TRUE,  'CRITICAL', 'Distributed denial of service'),
    (4,  'DoS GoldenEye',       'DoS',          TRUE,  'HIGH',     'HTTP DoS via GoldenEye'),
    (5,  'FTP-Patator',         'Brute Force',  TRUE,  'HIGH',     'FTP brute-force login'),
    (6,  'SSH-Patator',         'Brute Force',  TRUE,  'HIGH',     'SSH brute-force login'),
    (7,  'DoS slowloris',       'DoS',          TRUE,  'HIGH',     'Slow HTTP DoS attack'),
    (8,  'DoS Slowhttptest',    'DoS',          TRUE,  'HIGH',     'Slow HTTP test DoS'),
    (9,  'Bot',                 'Botnet',       TRUE,  'CRITICAL', 'Botnet C&C traffic'),
    (10, 'Web Attack XSS',      'Web Attack',   TRUE,  'HIGH',     'Cross-site scripting'),
    (11, 'Web Attack Brute Force','Web Attack', TRUE,  'HIGH',     'Web login brute force'),
    (12, 'Web Attack Sql Injection','Web Attack',TRUE, 'CRITICAL', 'SQL injection attempt'),
    (13, 'Infiltration',        'Infiltration', TRUE,  'CRITICAL', 'Network infiltration'),
    (14, 'Heartbleed',          'Exploit',      TRUE,  'CRITICAL', 'Heartbleed SSL exploit')
ON CONFLICT DO NOTHING;


-- -------------------------------------------------------
-- Fact Table: Network Events
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS fact_network_events (
    -- Identifiers
    event_id            VARCHAR PRIMARY KEY,
    row_key             VARCHAR,                    -- HBase row key for cross-store lookup
    source_file         VARCHAR,                    -- originating CSV/Parquet file

    -- Timestamps
    flow_timestamp      TIMESTAMP,
    event_date          DATE,                       -- partition helper
    processing_ts       TIMESTAMP DEFAULT current_timestamp,

    -- Network identifiers
    src_ip              VARCHAR,
    dst_ip              VARCHAR,
    src_port            BIGINT,
    dst_port            BIGINT,
    protocol            VARCHAR,

    -- Flow volume metrics
    flow_duration       DOUBLE,
    total_fwd_packets   BIGINT,
    total_bwd_packets   BIGINT,
    total_fwd_bytes     BIGINT,
    total_bwd_bytes     BIGINT,
    flow_bytes_per_sec  DOUBLE,
    flow_pkts_per_sec   DOUBLE,

    -- Forward packet stats
    fwd_pkt_len_max     DOUBLE,
    fwd_pkt_len_min     DOUBLE,
    fwd_pkt_len_mean    DOUBLE,
    fwd_pkt_len_std     DOUBLE,

    -- Backward packet stats
    bwd_pkt_len_max     DOUBLE,
    bwd_pkt_len_min     DOUBLE,
    bwd_pkt_len_mean    DOUBLE,
    bwd_pkt_len_std     DOUBLE,

    -- Inter-arrival times
    flow_iat_mean       DOUBLE,
    flow_iat_std        DOUBLE,
    flow_iat_max        DOUBLE,
    flow_iat_min        DOUBLE,

    -- TCP flags
    fin_flag_count      BIGINT,
    syn_flag_count      BIGINT,
    rst_flag_count      BIGINT,
    psh_flag_count      BIGINT,
    ack_flag_count      BIGINT,
    urg_flag_count      BIGINT,

    -- Detection results
    label               VARCHAR,
    is_malicious        BOOLEAN DEFAULT FALSE,
    predicted_class     VARCHAR,
    confidence          DOUBLE,
    anomaly_flags       VARCHAR,                    -- JSON array string
    alert_severity      VARCHAR,
    attack_id           INTEGER REFERENCES dim_attack_types(attack_id)
);

-- -------------------------------------------------------
-- Aggregation: Hourly Traffic
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS agg_hourly_traffic (
    hour_bucket         TIMESTAMP PRIMARY KEY,      -- truncated to hour
    total_flows         BIGINT DEFAULT 0,
    malicious_flows     BIGINT DEFAULT 0,
    benign_flows        BIGINT DEFAULT 0,
    total_bytes         DOUBLE DEFAULT 0,
    total_packets       BIGINT DEFAULT 0,
    unique_src_ips      BIGINT DEFAULT 0,
    unique_dst_ips      BIGINT DEFAULT 0,
    avg_flow_duration   DOUBLE,
    top_protocol        VARCHAR,
    updated_at          TIMESTAMP DEFAULT current_timestamp
);

-- -------------------------------------------------------
-- Aggregation: Daily Summary
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS agg_daily_summary (
    summary_date        DATE PRIMARY KEY,
    total_flows         BIGINT DEFAULT 0,
    malicious_flows     BIGINT DEFAULT 0,
    benign_flows        BIGINT DEFAULT 0,
    malicious_pct       DOUBLE DEFAULT 0,
    total_bytes         DOUBLE DEFAULT 0,
    unique_src_ips      BIGINT DEFAULT 0,
    unique_dst_ips      BIGINT DEFAULT 0,
    top_attack_type     VARCHAR,
    attack_type_counts  VARCHAR,                    -- JSON object string
    updated_at          TIMESTAMP DEFAULT current_timestamp
);

-- -------------------------------------------------------
-- Aggregation: Attack Categories
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS agg_attack_categories (
    label               VARCHAR PRIMARY KEY,
    category            VARCHAR,
    total_count         BIGINT DEFAULT 0,
    last_seen           TIMESTAMP,
    first_seen          TIMESTAMP,
    avg_confidence      DOUBLE,
    updated_at          TIMESTAMP DEFAULT current_timestamp
);

-- -------------------------------------------------------
-- Rolling Window Metrics (recent alerts/anomalies)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS agg_window_metrics (
    window_id           VARCHAR PRIMARY KEY,        -- e.g. "1h", "5m"
    window_start        TIMESTAMP,
    window_end          TIMESTAMP,
    total_flows         BIGINT DEFAULT 0,
    malicious_flows     BIGINT DEFAULT 0,
    alert_count         BIGINT DEFAULT 0,
    avg_flow_bytes      DOUBLE,
    unique_src_ips      BIGINT DEFAULT 0,
    computed_at         TIMESTAMP DEFAULT current_timestamp
);

-- -------------------------------------------------------
-- Alert Events (high-severity records requiring action)
-- -------------------------------------------------------
CREATE TABLE IF NOT EXISTS alert_events (
    alert_id            VARCHAR PRIMARY KEY,
    event_id            VARCHAR REFERENCES fact_network_events(event_id),
    alert_severity      VARCHAR NOT NULL,            -- LOW / MEDIUM / HIGH / CRITICAL
    alert_type          VARCHAR,
    src_ip              VARCHAR,
    dst_ip              VARCHAR,
    dst_port            BIGINT,
    protocol            VARCHAR,
    label               VARCHAR,
    confidence          DOUBLE,
    triggered_at        TIMESTAMP DEFAULT current_timestamp,
    acknowledged        BOOLEAN DEFAULT FALSE,
    acknowledged_at     TIMESTAMP,
    notes               VARCHAR
);
