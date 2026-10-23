"""
Unit tests for Apache HBase client, row key engineering, and fallback storage.
"""

from cyberwatch.storage.hbase_client import FallbackHBaseClient, generate_row_key


def test_row_key_generation_and_uniqueness():
    rk1 = generate_row_key("192.168.1.100", "2026-10-23T12:00:00Z", "flow-001")
    rk2 = generate_row_key("192.168.1.100", "2026-10-23T12:00:00Z", "flow-002")
    rk3 = generate_row_key("10.0.0.1", "2026-10-23T12:00:00Z", "flow-001")

    assert rk1 != rk2
    assert rk1 != rk3
    assert len(rk1.split("_")) == 3


def test_row_key_hotspotting_prevention():
    """
    Ensure reversed timestamp places recent events in descending bucket order.
    """
    earlier_ts = "2026-10-23T10:00:00Z"
    later_ts = "2026-10-23T12:00:00Z"

    rk_earlier = generate_row_key("192.168.1.1", earlier_ts, "flow-a")
    rk_later = generate_row_key("192.168.1.1", later_ts, "flow-b")

    # Lexicographically, later timestamp should have smaller bucket number (scanned first)
    assert rk_later < rk_earlier


def test_fallback_hbase_storage():
    client = FallbackHBaseClient()
    assert client.is_fallback_mode() is True
    assert client.is_connected() is False

    event = {
        "src_ip": "10.0.0.5",
        "dst_ip": "192.168.1.1",
        "src_port": 1234,
        "dst_port": 80,
        "protocol": 6,
        "label": "BENIGN",
        "is_malicious": False,
    }
    rk = "test_rk_001"
    client.put_event(rk, event)

    retrieved = client.get_event(rk)
    assert retrieved is not None
    assert retrieved["src_ip"] == "10.0.0.5"
    assert retrieved["is_malicious"] is False

    recent = client.scan_recent_events(limit=5)
    assert len(recent) >= 1
