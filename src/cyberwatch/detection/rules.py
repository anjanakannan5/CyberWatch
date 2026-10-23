"""
CyberWatch Anomaly Detection Rules Module

Implements configurable anomaly detection heuristics that complement supervised ML predictions:
1. RULE_HIGH_CONNECTION_VOLUME: Source IP initiating excessive concurrent connections
2. RULE_PORT_SCAN: Source IP attempting connections across wide range of destination ports
3. RULE_HIGH_PACKET_RATE: Abnormally high packets per second indicating flood/DoS
4. RULE_HIGH_TRAFFIC_VOLUME: Source exceeding aggregate byte volume threshold in time window
5. ML_MALICIOUS_DETECTION: Supervised classification alert

Rules clearly prefix alerts with 'RULE_' to distinguish heuristic indicators
from machine-learning model predictions ('ML_').
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from cyberwatch.detection.severity import AlertSeverity, calculate_severity, format_alert

logger = logging.getLogger(__name__)


class AnomalyRules:
    """
    Configurable threshold-based anomaly detection engine.
    """

    def __init__(
        self,
        high_conn_threshold: int = 100,
        port_scan_threshold: int = 15,
        high_packet_rate: float = 5000.0,
        high_bytes_threshold: float = 50_000_000.0,  # 50 MB in window
    ):
        self.HIGH_CONN_THRESHOLD = high_conn_threshold
        self.PORT_SCAN_THRESHOLD = port_scan_threshold
        self.HIGH_PACKET_RATE = high_packet_rate
        self.HIGH_BYTES_THRESHOLD = high_bytes_threshold

    def evaluate_event(self, event: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Evaluate an individual flow event for single-record rule violations.
        """
        alerts: list[dict[str, Any]] = []
        now_str = event.get("timestamp") or datetime.now(timezone.utc).isoformat()
        src_ip = event.get("src_ip", "0.0.0.0")
        dst_ip = event.get("dst_ip", "0.0.0.0")
        event_id = str(event.get("flow_id", uuid.uuid4()))

        # Rule 1: High packet rate
        packets_per_sec = float(event.get("flow_packets_per_sec", 0.0) or 0.0)
        if packets_per_sec > self.HIGH_PACKET_RATE:
            severity = AlertSeverity.CRITICAL if packets_per_sec > 20000 else AlertSeverity.HIGH
            alerts.append(format_alert({
                "alert_id": f"alt-rate-{uuid.uuid4().hex[:8]}",
                "event_id": event_id,
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "alert_type": "RULE_HIGH_PACKET_RATE",
                "severity": severity,
                "description": f"Abnormal packet rate ({packets_per_sec:.1f} pkt/s) from {src_ip} targeting {dst_ip}",
                "timestamp": now_str,
                "is_ml_prediction": False,
                "rule_name": "HIGH_PACKET_RATE_THRESHOLD",
                "confidence": 1.0,
            }))

        # Rule 2: RST flag storm (indicative of port scans / rejected probes)
        rst_flags = int(event.get("rst_flag_count", 0) or 0)
        syn_flags = int(event.get("syn_flag_count", 0) or 0)
        if rst_flags >= 1 and syn_flags >= 1 and event.get("total_bwd_packets", 0) == 0:
            alerts.append(format_alert({
                "alert_id": f"alt-probe-{uuid.uuid4().hex[:8]}",
                "event_id": event_id,
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "alert_type": "RULE_RECONNAISSANCE_PROBE",
                "severity": AlertSeverity.MEDIUM,
                "description": f"Suspicious SYN/RST probe with zero response from {dst_ip}",
                "timestamp": now_str,
                "is_ml_prediction": False,
                "rule_name": "PROBE_SIGNATURE",
                "confidence": 0.85,
            }))

        # Rule 3: ML model prediction evaluation (if predictions already attached)
        predicted_class = event.get("predicted_class") or event.get("prediction")
        if predicted_class and str(predicted_class).lower() not in ("0", "benign", "0.0", "false"):
            conf = float(event.get("confidence", 0.90) or 0.90)
            attack_name = event.get("attack_category") or event.get("label") or "Malicious Activity"
            alerts.append(format_alert({
                "alert_id": f"alt-ml-{uuid.uuid4().hex[:8]}",
                "event_id": event_id,
                "src_ip": src_ip,
                "dst_ip": dst_ip,
                "alert_type": "ML_MALICIOUS_DETECTION",
                "severity": calculate_severity(str(attack_name), confidence=conf, is_ml_prediction=True),
                "description": f"Spark ML model classified flow as {attack_name} (Confidence: {conf*100:.1f}%)",
                "timestamp": now_str,
                "is_ml_prediction": True,
                "rule_name": "SPARK_MLLIB_CLASSIFIER",
                "confidence": conf,
            }))

        return alerts

    def evaluate_window_aggregate(self, aggregate_row: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Evaluate sliding-window or group aggregates for stateful anomalies.
        """
        alerts: list[dict[str, Any]] = []
        src_ip = aggregate_row.get("src_ip", "0.0.0.0")
        flow_count = int(aggregate_row.get("total_connections", 0) or aggregate_row.get("total_flows", 0))
        scanned_ports = int(aggregate_row.get("target_ports_scanned", 0) or aggregate_row.get("unique_dest_ports", 0))
        total_bytes = float(aggregate_row.get("total_volume_bytes", 0.0) or aggregate_row.get("total_bytes", 0.0))
        timestamp = aggregate_row.get("timestamp") or datetime.now(timezone.utc).isoformat()

        # Check port scan rule
        if scanned_ports >= self.PORT_SCAN_THRESHOLD:
            alerts.append(format_alert({
                "alert_id": f"alt-pscan-{uuid.uuid4().hex[:8]}",
                "src_ip": src_ip,
                "dst_ip": aggregate_row.get("dst_ip", "Multiple"),
                "alert_type": "RULE_PORT_SCAN",
                "severity": AlertSeverity.HIGH,
                "description": f"Port scan detected: {src_ip} probed {scanned_ports} distinct ports within observation window",
                "timestamp": timestamp,
                "is_ml_prediction": False,
                "rule_name": "PORT_SCAN_THRESHOLD",
                "confidence": 0.95,
            }))

        # Check high connection volume rule
        if flow_count >= self.HIGH_CONN_THRESHOLD:
            alerts.append(format_alert({
                "alert_id": f"alt-flood-{uuid.uuid4().hex[:8]}",
                "src_ip": src_ip,
                "dst_ip": aggregate_row.get("dst_ip", "Multiple"),
                "alert_type": "RULE_HIGH_CONNECTION_VOLUME",
                "severity": AlertSeverity.CRITICAL if flow_count > 1000 else AlertSeverity.HIGH,
                "description": f"Excessive connection volume: {src_ip} generated {flow_count} flows in window",
                "timestamp": timestamp,
                "is_ml_prediction": False,
                "rule_name": "HIGH_CONNECTION_VOLUME_THRESHOLD",
                "confidence": 0.90,
            }))

        # Check high volume bytes rule
        if total_bytes >= self.HIGH_BYTES_THRESHOLD:
            alerts.append(format_alert({
                "alert_id": f"alt-vol-{uuid.uuid4().hex[:8]}",
                "src_ip": src_ip,
                "dst_ip": aggregate_row.get("dst_ip", "Multiple"),
                "alert_type": "RULE_HIGH_TRAFFIC_VOLUME",
                "severity": AlertSeverity.HIGH,
                "description": f"High data exfiltration/transfer volume: {total_bytes / 1e6:.1f} MB from {src_ip}",
                "timestamp": timestamp,
                "is_ml_prediction": False,
                "rule_name": "HIGH_TRAFFIC_VOLUME_THRESHOLD",
                "confidence": 0.85,
            }))

        return alerts
