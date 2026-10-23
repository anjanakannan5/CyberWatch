"""
CyberWatch Detection Severity Calculation Module

Provides severity enumeration and scoring algorithms for detected anomalies and attacks.
"""

from __future__ import annotations

import enum
from typing import Any


class AlertSeverity(str, enum.Enum):
    """Alert severity levels aligned with SOC triage tiers."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


SEVERITY_SCORES: dict[AlertSeverity, int] = {
    AlertSeverity.CRITICAL: 5,
    AlertSeverity.HIGH: 4,
    AlertSeverity.MEDIUM: 3,
    AlertSeverity.LOW: 2,
    AlertSeverity.INFO: 1,
}


def severity_to_int(severity: AlertSeverity | str) -> int:
    """Map severity enum or string to numeric rank 1-5."""
    if isinstance(severity, AlertSeverity):
        return SEVERITY_SCORES.get(severity, 1)
    try:
        sev_enum = AlertSeverity(str(severity).upper())
        return SEVERITY_SCORES.get(sev_enum, 1)
    except ValueError:
        return 1


def calculate_severity(
    alert_type: str,
    confidence: float = 0.5,
    is_ml_prediction: bool = False,
    connection_count: int = 1,
    malicious_ratio: float = 0.0,
) -> AlertSeverity:
    """
    Calculate alert severity based on attack type, ML confidence, and aggregated flow traits.
    """
    upper_type = alert_type.upper()

    # Rule-based critical attacks
    if "DDOS" in upper_type or "HEARTBLEED" in upper_type or "INFILTRATION" in upper_type:
        return AlertSeverity.CRITICAL

    # High volume or high severity attacks
    if "DOS" in upper_type or "BRUTE_FORCE" in upper_type or "PORT_SCAN" in upper_type:
        if connection_count > 500 or malicious_ratio > 0.8:
            return AlertSeverity.CRITICAL
        return AlertSeverity.HIGH

    # ML predictions with high confidence
    if is_ml_prediction:
        if confidence >= 0.90:
            return AlertSeverity.HIGH
        elif confidence >= 0.70:
            return AlertSeverity.MEDIUM
        return AlertSeverity.LOW

    # Scanning or reconnaissance
    if "SCAN" in upper_type or "RECON" in upper_type:
        return AlertSeverity.MEDIUM

    return AlertSeverity.LOW


def format_alert(alert_dict: dict[str, Any]) -> dict[str, Any]:
    """Ensure standard JSON-serializable alert structure with severity score."""
    sev = alert_dict.get("severity", AlertSeverity.LOW)
    if not isinstance(sev, AlertSeverity):
        try:
            sev = AlertSeverity(str(sev).upper())
        except ValueError:
            sev = AlertSeverity.LOW

    return {
        "alert_id": alert_dict.get("alert_id", "alt-unknown"),
        "event_id": alert_dict.get("event_id", ""),
        "src_ip": alert_dict.get("src_ip", "0.0.0.0"),
        "dst_ip": alert_dict.get("dst_ip", "0.0.0.0"),
        "alert_type": alert_dict.get("alert_type", "RULE_UNKNOWN"),
        "severity": sev.value,
        "severity_score": severity_to_int(sev),
        "description": alert_dict.get("description", "Suspicious traffic detected"),
        "timestamp": alert_dict.get("timestamp", ""),
        "is_ml_prediction": bool(alert_dict.get("is_ml_prediction", False)),
        "rule_name": alert_dict.get("rule_name", "ANOMALY_RULE"),
        "confidence": float(alert_dict.get("confidence", 1.0)),
    }
