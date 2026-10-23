-- ============================================================================
-- CyberWatch SQL Analytics: Attack Trends and Threat Distribution
-- Supported on: Apache Spark SQL and DuckDB Analytical Warehouse
-- ============================================================================

-- 1. Attack Category Breakdown with Volume and Packet Rate
SELECT
    label AS attack_category,
    COUNT(*) AS total_flows,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage_of_traffic,
    SUM(total_fwd_bytes + total_bwd_bytes) AS total_bytes,
    ROUND(AVG(flow_duration), 2) AS avg_duration_ms,
    ROUND(AVG(flow_packets_per_sec), 2) AS avg_packets_per_sec
FROM fact_network_events
GROUP BY label
ORDER BY total_flows DESC;

-- 2. Threat Severity Analysis by Attack Family
SELECT
    attack_category,
    is_malicious,
    COUNT(*) AS flow_count,
    ROUND(AVG(flow_bytes_per_sec), 2) AS avg_bandwidth_bps,
    MAX(flow_packets_per_sec) AS peak_packet_rate
FROM fact_network_events
GROUP BY attack_category, is_malicious
ORDER BY is_malicious DESC, flow_count DESC;

-- 3. Top Attacking Source IPs (Reconnaissance and Floods)
SELECT
    src_ip,
    COUNT(*) AS connection_attempts,
    COUNT(DISTINCT dst_ip) AS victims_targeted,
    COUNT(DISTINCT dst_port) AS target_ports_scanned,
    SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS malicious_flows,
    ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS malicious_ratio_pct
FROM fact_network_events
GROUP BY src_ip
HAVING COUNT(*) >= 10
ORDER BY malicious_flows DESC, connection_attempts DESC
LIMIT 20;
