"""
CyberWatch DuckDB Analytical Warehouse Repository

Provides analytical OLAP querying over historical network traffic and threat trends:
- Stores structured fact and dimension tables (fact_network_events, dim_attack_types, aggregates)
- Fast vectorized analytics for REST API dashboards
- Parameterized queries to eliminate SQL injection vulnerabilities
- Export options to Parquet and CSV

Why DuckDB + HBase?
  HBase is the wide-column operational database optimized for high-throughput single-row
  lookups and recent time-slice key-value scans by row key.
  DuckDB is the in-process columnar analytical database optimized for complex aggregations,
  group-by operations, and multi-dimensional historical reporting.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

logger = logging.getLogger(__name__)


class DuckDBRepository:
    """Analytical data warehouse repository backed by DuckDB."""

    def __init__(self, db_path: str | Path = "./data/cyberwatch.duckdb"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: duckdb.DuckDBPyConnection | None = None

    def connect(self) -> None:
        """Open connection and ensure schema is initialized."""
        if self._conn is None:
            self._conn = duckdb.connect(str(self.db_path))
            self.initialize_schema()

    def close(self) -> None:
        """Close database connection."""
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    def initialize_schema(self) -> None:
        """Create analytical fact, dimension, and aggregation tables."""
        if self._conn is None:
            return

        schema_sql = """
        -- Dimension table: Attack types
        CREATE TABLE IF NOT EXISTS dim_attack_types (
            attack_id VARCHAR PRIMARY KEY,
            attack_name VARCHAR NOT NULL,
            category VARCHAR NOT NULL,
            severity_default VARCHAR NOT NULL,
            description VARCHAR
        );

        -- Fact table: Network events
        CREATE TABLE IF NOT EXISTS fact_network_events (
            flow_id VARCHAR PRIMARY KEY,
            src_ip VARCHAR NOT NULL,
            dst_ip VARCHAR NOT NULL,
            src_port INTEGER,
            dst_port INTEGER,
            protocol INTEGER,
            timestamp VARCHAR NOT NULL,
            event_time TIMESTAMP,
            flow_duration BIGINT,
            total_fwd_packets INTEGER,
            total_bwd_packets INTEGER,
            total_fwd_bytes BIGINT,
            total_bwd_bytes BIGINT,
            flow_bytes_per_sec DOUBLE,
            flow_packets_per_sec DOUBLE,
            label VARCHAR NOT NULL,
            attack_category VARCHAR,
            is_malicious BOOLEAN NOT NULL,
            is_synthetic BOOLEAN DEFAULT FALSE,
            ingestion_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Aggregated: 5-minute sliding windows
        CREATE TABLE IF NOT EXISTS agg_window_metrics (
            window_start TIMESTAMP,
            window_end TIMESTAMP,
            protocol INTEGER,
            total_flows BIGINT,
            malicious_flows BIGINT,
            benign_flows BIGINT,
            unique_sources BIGINT,
            total_bytes BIGINT,
            malicious_rate DOUBLE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Alerts table
        CREATE TABLE IF NOT EXISTS alert_events (
            alert_id VARCHAR PRIMARY KEY,
            event_id VARCHAR,
            src_ip VARCHAR,
            dst_ip VARCHAR,
            alert_type VARCHAR,
            severity VARCHAR,
            description VARCHAR,
            timestamp VARCHAR,
            confidence DOUBLE,
            is_ml_prediction BOOLEAN,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        -- Convenience views for API queries
        CREATE VIEW IF NOT EXISTS network_events AS
        SELECT
            flow_id AS event_id,
            flow_id,
            src_ip,
            dst_ip,
            src_port,
            dst_port,
            protocol,
            timestamp,
            event_time,
            flow_duration,
            total_fwd_packets,
            total_bwd_packets,
            total_fwd_bytes,
            total_bwd_bytes,
            flow_bytes_per_sec,
            flow_packets_per_sec,
            label,
            attack_category,
            is_malicious,
            is_synthetic
        FROM fact_network_events;
        """
        self._conn.execute(schema_sql)

    def execute_query(self, query: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        """Execute parameterized SQL query and return results as list of dictionaries."""
        self.connect()
        assert self._conn is not None
        try:
            if params:
                rel = self._conn.execute(query, params)
            else:
                rel = self._conn.execute(query)
            df = rel.df()
            return df.to_dict(orient="records")
        except Exception as e:
            logger.error(f"DuckDB query execution failed: {e}\nQuery: {query}")
            return []

    def insert_events(self, events: list[dict[str, Any]]) -> int:
        """Insert a batch of event dictionaries into fact_network_events."""
        if not events:
            return 0
        self.connect()
        assert self._conn is not None

        clean_events = []
        for ev in events:
            clean_events.append({
                "flow_id": str(ev.get("flow_id", "")),
                "src_ip": str(ev.get("src_ip", "")),
                "dst_ip": str(ev.get("dst_ip", "")),
                "src_port": int(ev.get("src_port", 0) or 0),
                "dst_port": int(ev.get("dst_port", 0) or 0),
                "protocol": int(ev.get("protocol", 6) or 6),
                "timestamp": str(ev.get("timestamp", "")),
                "event_time": None,
                "flow_duration": int(ev.get("flow_duration", 0) or 0),
                "total_fwd_packets": int(ev.get("total_fwd_packets", 0) or 0),
                "total_bwd_packets": int(ev.get("total_bwd_packets", 0) or 0),
                "total_fwd_bytes": int(ev.get("total_fwd_bytes", 0) or 0),
                "total_bwd_bytes": int(ev.get("total_bwd_bytes", 0) or 0),
                "flow_bytes_per_sec": float(ev.get("flow_bytes_per_sec", 0.0) or 0.0),
                "flow_packets_per_sec": float(ev.get("flow_packets_per_sec", 0.0) or 0.0),
                "label": str(ev.get("label", "BENIGN")),
                "attack_category": str(ev.get("attack_category", ev.get("label", "BENIGN"))),
                "is_malicious": bool(ev.get("is_malicious", False)),
                "is_synthetic": bool(ev.get("is_synthetic", False)),
            })

        df = pd.DataFrame(clean_events)
        self._conn.register("df_temp_events", df)
        cols = ", ".join(clean_events[0].keys())
        self._conn.execute(f"""
            INSERT OR REPLACE INTO fact_network_events ({cols})
            SELECT {cols} FROM df_temp_events
        """)
        self._conn.unregister("df_temp_events")
        return len(clean_events)

    def insert_alerts(self, alerts: list[dict[str, Any]]) -> int:
        """Insert generated alerts."""
        if not alerts:
            return 0
        self.connect()
        assert self._conn is not None

        clean_alerts = []
        for a in alerts:
            clean_alerts.append({
                "alert_id": str(a.get("alert_id", "")),
                "event_id": str(a.get("event_id", "")),
                "src_ip": str(a.get("src_ip", "")),
                "dst_ip": str(a.get("dst_ip", "")),
                "alert_type": str(a.get("alert_type", "")),
                "severity": str(a.get("severity", "LOW")),
                "description": str(a.get("description", "")),
                "timestamp": str(a.get("timestamp", "")),
                "confidence": float(a.get("confidence", 1.0) or 1.0),
                "is_ml_prediction": bool(a.get("is_ml_prediction", False)),
            })

        df = pd.DataFrame(clean_alerts)
        self._conn.register("df_temp_alerts", df)
        self._conn.execute("""
            INSERT OR REPLACE INTO alert_events (
                alert_id, event_id, src_ip, dst_ip, alert_type,
                severity, description, timestamp, confidence, is_ml_prediction
            )
            SELECT * FROM df_temp_alerts
        """)
        self._conn.unregister("df_temp_alerts")
        return len(clean_alerts)

    def get_overview_stats(self) -> dict[str, Any]:
        """Aggregate high-level overview metrics."""
        query = """
        SELECT
            COUNT(*) AS total_events,
            COALESCE(SUM(CASE WHEN is_malicious = false THEN 1 ELSE 0 END), 0) AS benign_count,
            COALESCE(SUM(CASE WHEN is_malicious = true THEN 1 ELSE 0 END), 0) AS malicious_count,
            COALESCE(COUNT(DISTINCT src_ip), 0) AS unique_sources,
            COALESCE(SUM(total_fwd_bytes + total_bwd_bytes), 0) AS total_bytes
        FROM fact_network_events
        """
        rows = self.execute_query(query)
        if not rows or rows[0].get("total_events", 0) == 0:
            return {
                "total_events": 0,
                "benign_count": 0,
                "malicious_count": 0,
                "benign_pct": 0.0,
                "malicious_pct": 0.0,
                "active_alerts": 0,
                "empty_state": True,
                "instructions": "Start replay via 'python scripts/replay_dataset.py' or click 'Start Simulation'.",
            }

        r = rows[0]
        total = r["total_events"]
        mal = r["malicious_count"]
        ben = r["benign_count"]

        # Alert count
        alert_rows = self.execute_query("SELECT COUNT(*) AS alert_cnt FROM alert_events")
        alert_cnt = alert_rows[0]["alert_cnt"] if alert_rows else 0

        return {
            "total_events": int(total),
            "benign_count": int(ben),
            "malicious_count": int(mal),
            "benign_pct": round((ben / total * 100), 1) if total > 0 else 0.0,
            "malicious_pct": round((mal / total * 100), 1) if total > 0 else 0.0,
            "active_alerts": int(alert_cnt),
            "empty_state": False,
        }

    def get_attack_distribution(self) -> list[dict[str, Any]]:
        """Aggregate flows by attack label."""
        query = """
        SELECT
            label,
            COUNT(*) AS count,
            ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_bytes
        FROM fact_network_events
        GROUP BY label
        ORDER BY count DESC
        """
        return self.execute_query(query)

    def get_protocol_distribution(self) -> list[dict[str, Any]]:
        """Aggregate flows by transport protocol."""
        query = """
        SELECT
            protocol,
            CASE
                WHEN protocol = 6 THEN 'TCP'
                WHEN protocol = 17 THEN 'UDP'
                WHEN protocol = 1 THEN 'ICMP'
                ELSE 'OTHER'
            END AS protocol_name,
            COUNT(*) AS count,
            COALESCE(SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END), 0) AS malicious_count
        FROM fact_network_events
        GROUP BY protocol
        ORDER BY count DESC
        """
        return self.execute_query(query)

    def get_window_metrics(self, limit: int = 20) -> list[dict[str, Any]]:
        """Get 5-minute sliding window metrics."""
        query = f"""
        SELECT *
        FROM agg_window_metrics
        ORDER BY window_start DESC
        LIMIT {limit}
        """
        rows = self.execute_query(query)
        # If aggregate table has no rows, compute on the fly from fact_network_events
        if not rows:
            on_the_fly = """
            SELECT
                SUBSTRING(timestamp, 1, 16) AS window_start,
                COUNT(*) AS total_flows,
                COALESCE(SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END), 0) AS malicious_flows,
                COALESCE(SUM(CASE WHEN is_malicious = false THEN 1 ELSE 0 END), 0) AS benign_flows,
                ROUND(COALESCE(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END), 0) / COUNT(*), 4) AS malicious_rate,
                COALESCE(SUM(total_fwd_bytes + total_bwd_bytes), 0) AS total_bytes
            FROM fact_network_events
            GROUP BY SUBSTRING(timestamp, 1, 16)
            ORDER BY window_start DESC
            LIMIT 15
            """
            return self.execute_query(on_the_fly)
        return rows

    def export_to_parquet(self, query: str, output_path: str | Path) -> None:
        """Export query output to Parquet file."""
        self.connect()
        assert self._conn is not None
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        self._conn.execute(f"COPY ({query}) TO '{out_p}' (FORMAT PARQUET)")

    def export_to_csv(self, query: str, output_path: str | Path) -> None:
        """Export query output to CSV file."""
        self.connect()
        assert self._conn is not None
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        self._conn.execute(f"COPY ({query}) TO '{out_p}' (HEADER, DELIMITER ',')")


_repo_instance: DuckDBRepository | None = None


def get_duckdb_repository(db_path: str | Path = "./data/cyberwatch.duckdb") -> DuckDBRepository:
    """Singleton getter for DuckDB analytical repository."""
    global _repo_instance
    if _repo_instance is None:
        _repo_instance = DuckDBRepository(db_path=db_path)
        _repo_instance.connect()
    return _repo_instance
