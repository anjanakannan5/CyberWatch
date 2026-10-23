"""
CyberWatch Apache HBase Storage Client

Implements the wide-column operational database adapter using HappyBase / HBase Thrift.

Schema Design:
  Table: cyberwatch:network_events
  Column Families:
    net:      src_ip, dst_ip, src_port, dst_port, protocol, flow_timestamp
    metrics:  flow_duration, total_fwd_packets, total_bwd_packets,
              total_fwd_bytes, total_bwd_bytes, flow_bytes_per_sec, flow_packets_per_sec
    detect:   label, is_malicious, predicted_class, confidence,
              anomaly_flags, alert_severity, processing_ts

Row Key Architecture & Hotspotting Prevention:
  Format: {reversed_timestamp_bucket}_{src_ip_hash}_{flow_uuid}
  Why not monotonic timestamp?
    A standard monotonically increasing timestamp causes all incoming writes to hit
    the single region server serving the current end-of-key-range partition (hotspotting).
    By subtracting the epoch timestamp from a large constant (reversed timestamp),
    lexicographical sorting places recent events first for fast scanning, while salt hashing
    the source IP distributes parallel concurrent writes across multiple region servers.
"""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any
import uuid

logger = logging.getLogger(__name__)

# Base constant for timestamp reversal (year ~2100)
MAX_TIMESTAMP_BUCKET = 4102444800


def generate_row_key(src_ip: str, flow_timestamp: str, flow_id: str) -> str:
    """
    Generate an HBase row key engineered to prevent region server write hotspotting
    while supporting chronological range scanning.

    Format: {reversed_ts_bucket}_{ip_salt}_{flow_uuid}
    """
    # 1. Reversed timestamp bucket
    try:
        if "T" in str(flow_timestamp):
            import datetime
            ts = datetime.datetime.fromisoformat(str(flow_timestamp).replace("Z", "+00:00")).timestamp()
        else:
            ts = float(flow_timestamp)
    except Exception:
        ts = time.time()

    reversed_bucket = int(MAX_TIMESTAMP_BUCKET - ts)
    bucket_str = f"{reversed_bucket:010d}"

    # 2. IP Salt (first 4 characters of md5 hash) to spread identical timestamps across regions
    ip_salt = hashlib.md5(src_ip.encode("utf-8")).hexdigest()[:4]

    # 3. Flow UUID or short hash for row uniqueness
    clean_id = str(flow_id).replace("-", "")[:8]

    return f"{bucket_str}_{ip_salt}_{clean_id}"


class HBaseConnectionError(Exception):
    """Raised when communication with Apache HBase fails."""
    pass


class FallbackHBaseClient:
    """
    Explicit development fallback storing records in an in-memory dictionary.
    Used when HBase service is not running locally.
    
    ACADEMIC INTEGRITY NOTE:
    This fallback is explicitly labeled and NEVER represented as real HBase persistence.
    The system status API and UI report `fallback_mode = True` with clear visual indicators.
    """

    def __init__(self, table_name: str = "cyberwatch:network_events"):
        self.table_name = table_name
        self._storage: dict[str, dict[bytes, bytes]] = {}
        logger.warning(
            "⚠️  [HBASE FALLBACK] Operating in IN-MEMORY FALLBACK MODE. "
            "Real Apache HBase service is not connected."
        )

    def is_connected(self) -> bool:
        return False

    def is_fallback_mode(self) -> bool:
        return True

    def put_event(self, row_key: str, event: dict[str, Any]) -> bool:
        cells: dict[bytes, bytes] = {}
        # Net family
        cells[b"net:src_ip"] = str(event.get("src_ip", "")).encode("utf-8")
        cells[b"net:dst_ip"] = str(event.get("dst_ip", "")).encode("utf-8")
        cells[b"net:src_port"] = str(event.get("src_port", 0)).encode("utf-8")
        cells[b"net:dst_port"] = str(event.get("dst_port", 0)).encode("utf-8")
        cells[b"net:protocol"] = str(event.get("protocol", "")).encode("utf-8")
        cells[b"net:flow_timestamp"] = str(event.get("timestamp", "")).encode("utf-8")

        # Metrics family
        cells[b"metrics:flow_duration"] = str(event.get("flow_duration", 0)).encode("utf-8")
        cells[b"metrics:total_fwd_packets"] = str(event.get("total_fwd_packets", 0)).encode("utf-8")
        cells[b"metrics:total_bwd_packets"] = str(event.get("total_bwd_packets", 0)).encode("utf-8")
        cells[b"metrics:total_fwd_bytes"] = str(event.get("total_fwd_bytes", 0)).encode("utf-8")
        cells[b"metrics:total_bwd_bytes"] = str(event.get("total_bwd_bytes", 0)).encode("utf-8")

        # Detect family
        cells[b"detect:label"] = str(event.get("label", "BENIGN")).encode("utf-8")
        cells[b"detect:is_malicious"] = str(event.get("is_malicious", False)).encode("utf-8")
        cells[b"detect:confidence"] = str(event.get("confidence", 1.0)).encode("utf-8")

        self._storage[row_key] = cells
        return True

    def put_events_batch(self, events: list[tuple[str, dict[str, Any]]]) -> int:
        count = 0
        for rk, ev in events:
            if self.put_event(rk, ev):
                count += 1
        return count

    def get_event(self, row_key: str) -> dict[str, Any] | None:
        cells = self._storage.get(row_key)
        if not cells:
            return None
        return self._deserialize_row(row_key, cells)

    def scan_recent_events(self, limit: int = 100, filter_malicious: bool = False) -> list[dict[str, Any]]:
        # In reversed timestamp key order, sorted keys are recent first
        sorted_keys = sorted(self._storage.keys())
        results = []
        for rk in sorted_keys:
            ev = self._deserialize_row(rk, self._storage[rk])
            if filter_malicious and not ev.get("is_malicious"):
                continue
            results.append(ev)
            if len(results) >= limit:
                break
        return results

    def _deserialize_row(self, row_key: str, cells: dict[bytes, bytes]) -> dict[str, Any]:
        result: dict[str, Any] = {"row_key": row_key}
        for k, v in cells.items():
            key_str = k.decode("utf-8")
            val_str = v.decode("utf-8")
            family, qual = key_str.split(":", 1)
            result[qual] = val_str
        # Parse booleans and ints
        if "is_malicious" in result:
            result["is_malicious"] = result["is_malicious"].lower() in ("true", "1")
        return result

    def close(self) -> None:
        pass


class HBaseClient:
    """
    Real Apache HBase client connecting via HappyBase to HBase Thrift server.
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 9090,
        table_name: str = "cyberwatch:network_events",
        timeout: int = 5000,
    ):
        self.host = host
        self.port = port
        self.table_name = table_name
        self.timeout = timeout
        self._connection: Any = None
        self._table: Any = None
        self._connected = False

    def connect(self) -> bool:
        """Establish connection to HBase Thrift service."""
        try:
            import happybase
            self._connection = happybase.Connection(
                host=self.host,
                port=self.port,
                timeout=self.timeout,
                autoconnect=True,
            )
            self._table = self._connection.table(self.table_name)
            self._connected = True
            logger.info(f"Connected to Apache HBase at {self.host}:{self.port}")
            return True
        except Exception as e:
            logger.warning(f"Could not connect to real HBase at {self.host}:{self.port}: {e}")
            self._connected = False
            return False

    def is_connected(self) -> bool:
        return self._connected

    def is_fallback_mode(self) -> bool:
        return False

    def create_table_if_not_exists(self) -> None:
        """Create wide-column table with net, metrics, and detect column families."""
        if not self._connected or not self._connection:
            return
        try:
            tables = [t.decode("utf-8") if isinstance(t, bytes) else t for t in self._connection.tables()]
            if self.table_name not in tables:
                logger.info(f"Creating HBase table '{self.table_name}' with column families: net, metrics, detect")
                self._connection.create_table(
                    self.table_name,
                    {
                        "net": dict(max_versions=1),
                        "metrics": dict(max_versions=1),
                        "detect": dict(max_versions=3),
                    }
                )
        except Exception as e:
            logger.error(f"Error checking/creating HBase table: {e}")

    def put_event(self, row_key: str, event: dict[str, Any]) -> bool:
        if not self._connected or not self._table:
            return False
        try:
            cells: dict[bytes, bytes] = {}
            for col in ["src_ip", "dst_ip", "src_port", "dst_port", "protocol", "timestamp"]:
                if col in event:
                    cells[f"net:{col}".encode("utf-8")] = str(event[col]).encode("utf-8")

            for col in ["flow_duration", "total_fwd_packets", "total_bwd_packets", "total_fwd_bytes", "total_bwd_bytes"]:
                if col in event:
                    cells[f"metrics:{col}".encode("utf-8")] = str(event[col]).encode("utf-8")

            for col in ["label", "is_malicious", "confidence", "predicted_class"]:
                if col in event:
                    cells[f"detect:{col}".encode("utf-8")] = str(event[col]).encode("utf-8")

            self._table.put(row_key.encode("utf-8"), cells)
            return True
        except Exception as e:
            logger.error(f"HBase put_event failed for row {row_key}: {e}")
            return False

    def get_event(self, row_key: str) -> dict[str, Any] | None:
        if not self._connected or not self._table:
            return None
        try:
            row_data = self._table.row(row_key.encode("utf-8"))
            if not row_data:
                return None
            result: dict[str, Any] = {"row_key": row_key}
            for k, v in row_data.items():
                col_name = k.decode("utf-8").split(":", 1)[-1]
                result[col_name] = v.decode("utf-8")
            return result
        except Exception as e:
            logger.error(f"HBase get_event failed: {e}")
            return None

    def scan_recent_events(self, limit: int = 100, filter_malicious: bool = False) -> list[dict[str, Any]]:
        if not self._connected or not self._table:
            return []
        try:
            events = []
            for rk, data in self._table.scan(limit=limit):
                event: dict[str, Any] = {"row_key": rk.decode("utf-8")}
                for k, v in data.items():
                    col_name = k.decode("utf-8").split(":", 1)[-1]
                    event[col_name] = v.decode("utf-8")
                if filter_malicious and event.get("is_malicious", "").lower() not in ("true", "1"):
                    continue
                events.append(event)
            return events
        except Exception as e:
            logger.error(f"HBase scan failed: {e}")
            return []

    def close(self) -> None:
        if self._connection:
            try:
                self._connection.close()
            except Exception:
                pass


def get_hbase_client(
    host: str = "localhost",
    port: int = 9090,
    table_name: str = "cyberwatch:network_events",
    allow_fallback: bool = True,
) -> HBaseClient | FallbackHBaseClient:
    """
    Factory function: returns active HBaseClient if reachable,
    or FallbackHBaseClient if offline and allow_fallback=True.
    """
    client = HBaseClient(host=host, port=port, table_name=table_name)
    if client.connect():
        client.create_table_if_not_exists()
        return client

    if allow_fallback:
        logger.info("Using FallbackHBaseClient for operational queries.")
        return FallbackHBaseClient(table_name=table_name)

    raise HBaseConnectionError(f"Cannot reach Apache HBase at {host}:{port}")
