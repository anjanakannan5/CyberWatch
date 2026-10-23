"""
Unit tests for heuristic anomaly detection rules.
"""

from cyberwatch.detection.rules import AnomalyRules
from cyberwatch.detection.severity import AlertSeverity, calculate_severity, severity_to_int


def test_rule_label_convention():
    rules = AnomalyRules(high_packet_rate=1000.0)
    event = {
        "flow_id": "f-high-rate",
        "src_ip": "10.0.0.5",
        "dst_ip": "192.168.1.100",
        "flow_packets_per_sec": 5000.0,
        "timestamp": "2026-10-23T12:00:00Z",
    }
    alerts = rules.evaluate_event(event)

    assert len(alerts) > 0
    rule_alert = alerts[0]
    # Verify strict prefix convention: rule-based alerts MUST start with RULE_
    assert rule_alert["alert_type"].startswith("RULE_")
    assert rule_alert["is_ml_prediction"] is False


def test_port_scan_window_rule():
    rules = AnomalyRules(port_scan_threshold=10)
    window_row = {
        "src_ip": "192.168.1.200",
        "target_ports_scanned": 25,
        "total_connections": 30,
        "timestamp": "2026-10-23T12:05:00Z",
    }
    alerts = rules.evaluate_window_aggregate(window_row)

    assert len(alerts) > 0
    scan_alert = alerts[0]
    assert scan_alert["alert_type"] == "RULE_PORT_SCAN"
    assert scan_alert["severity"] in ("HIGH", "CRITICAL")


def test_severity_ordering():
    assert severity_to_int(AlertSeverity.CRITICAL) == 5
    assert severity_to_int(AlertSeverity.HIGH) == 4
    assert severity_to_int(AlertSeverity.MEDIUM) == 3
    assert severity_to_int(AlertSeverity.LOW) == 2
    assert severity_to_int(AlertSeverity.INFO) == 1
