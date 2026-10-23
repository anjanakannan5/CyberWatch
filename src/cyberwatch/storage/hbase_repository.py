"""
CyberWatch HBase Repository

Provides high-level repository operations on top of the HBase client:
- save_network_event(event)
- save_batch(events)
- get_event_by_id(flow_id_or_row_key)
- get_recent_events(limit, filter_malicious)
- get_events_by_src_ip(src_ip, limit)
"""

from __future__ import annotations

import logging
from typing import Any

from cyberwatch.storage.hbase_client import (
    FallbackHBaseClient,
    HBaseClient,
    generate_row_key,
    get_hbase_client,
)

logger = logging.getLogger(__name__)


class HBaseRepository:
    """Repository abstraction over HBaseClient / FallbackHBaseClient."""

    def __init__(self, client: HBaseClient | FallbackHBaseClient | None = None):
        self.client = client or get_hbase_client()

    def save_network_event(self, event: dict[str, Any]) -> str:
        """Persist a single network event, returning the generated row key."""
        src_ip = event.get("src_ip", "0.0.0.0")
        ts = event.get("timestamp", "")
        flow_id = event.get("flow_id", "flow")
        row_key = generate_row_key(src_ip, ts, flow_id)
        self.client.put_event(row_key, event)
        return row_key

    def save_batch(self, events: list[dict[str, Any]]) -> int:
        """Persist a collection of network events."""
        prepared: list[tuple[str, dict[str, Any]]] = []
        for ev in events:
            rk = generate_row_key(ev.get("src_ip", "0.0.0.0"), ev.get("timestamp", ""), ev.get("flow_id", "flow"))
            prepared.append((rk, ev))
        return self.client.put_events_batch(prepared)

    def get_event(self, row_key: str) -> dict[str, Any] | None:
        """Retrieve an event by row key."""
        return self.client.get_event(row_key)

    def get_recent_events(self, limit: int = 50, filter_malicious: bool = False) -> list[dict[str, Any]]:
        """Retrieve recent events."""
        return self.client.scan_recent_events(limit=limit, filter_malicious=filter_malicious)

    def is_fallback(self) -> bool:
        """Report whether operational persistence is in fallback mode."""
        return self.client.is_fallback_mode()

    def is_connected(self) -> bool:
        return self.client.is_connected()
