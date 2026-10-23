"""
Unit tests for CyberWatch schema and event validation.
"""

from cyberwatch.ingestion.validator import check_feature_leakage, validate_event_dict


def test_valid_event_dict():
    event = {
        "src_ip": "192.168.1.50",
        "dst_ip": "8.8.8.8",
        "src_port": 49152,
        "dst_port": 53,
        "protocol": 17,
        "timestamp": "2026-10-23T12:00:00Z",
    }
    is_valid, errors = validate_event_dict(event)
    assert is_valid is True
    assert len(errors) == 0


def test_invalid_event_missing_fields():
    event = {
        "src_ip": "192.168.1.50",
        # missing dst_ip, ports, protocol
    }
    is_valid, errors = validate_event_dict(event)
    assert is_valid is False
    assert len(errors) > 0


def test_invalid_port_range():
    event = {
        "src_ip": "192.168.1.50",
        "dst_ip": "8.8.8.8",
        "src_port": 70000,  # Invalid port > 65535
        "dst_port": 80,
        "protocol": 6,
        "timestamp": "2026-10-23T12:00:00Z",
    }
    is_valid, errors = validate_event_dict(event)
    assert is_valid is False
    assert any("out of valid port range" in e for e in errors)


def test_feature_leakage_detector():
    clean_features = ["flow_duration", "total_fwd_packets", "total_fwd_bytes"]
    assert check_feature_leakage(clean_features) is True

    leaked_features = ["flow_duration", "label", "is_malicious"]
    assert check_feature_leakage(leaked_features) is False
