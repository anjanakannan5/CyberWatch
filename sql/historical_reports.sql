-- ============================================================================
-- CyberWatch SQL Historical Reports
-- Multi-dimensional reporting queries for forensic audits and SOC review
-- ============================================================================

-- 1. Daily Security Summary Report
SELECT
    SUBSTRING(timestamp, 1, 10) AS report_date,
    COUNT(*) AS total_flows_observed,
    SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS total_attacks,
    ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS attack_rate_pct,
    COUNT(DISTINCT src_ip) AS unique_sources,
    COUNT(DISTINCT dst_ip) AS unique_destinations,
    ROUND(SUM(total_fwd_bytes + total_bwd_bytes) / (1024.0 * 1024.0), 2) AS total_traffic_mb
FROM fact_network_events
GROUP BY SUBSTRING(timestamp, 1, 10)
ORDER BY report_date DESC;

-- 2. Transport Protocol Effectiveness & Exploitation Report
SELECT
    protocol,
    CASE
        WHEN protocol = 6 THEN 'TCP (Transmission Control Protocol)'
        WHEN protocol = 17 THEN 'UDP (User Datagram Protocol)'
        WHEN protocol = 1 THEN 'ICMP (Internet Control Message Protocol)'
        ELSE 'OTHER'
    END AS protocol_description,
    COUNT(*) AS total_flows,
    SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS malicious_flows,
    ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS malicious_pct,
    ROUND(AVG(flow_duration), 2) AS avg_duration_ms
FROM fact_network_events
GROUP BY protocol
ORDER BY total_flows DESC;

-- 3. Targeted Destination Ports Summary (Service Exposure)
SELECT
    dst_port,
    CASE
        WHEN dst_port = 80 THEN 'HTTP'
        WHEN dst_port = 443 THEN 'HTTPS'
        WHEN dst_port = 22 THEN 'SSH'
        WHEN dst_port = 21 THEN 'FTP'
        WHEN dst_port = 53 THEN 'DNS'
        WHEN dst_port = 8080 THEN 'HTTP-Alt'
        ELSE 'OTHER/HIGH'
    END AS service_name,
    COUNT(*) AS target_count,
    SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS attacks_targeted,
    COUNT(DISTINCT src_ip) AS distinct_attackers
FROM fact_network_events
GROUP BY dst_port
ORDER BY attacks_targeted DESC, target_count DESC
LIMIT 15;
