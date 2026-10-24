"""
CyberWatch Service Layer

Coordinates:
- DuckDB queries for historical analytics
- HBase queries for event retrieval
- ML metrics loading
- Kafka/Spark process management
- Alert aggregation

All data returned is REAL data from actual backend systems.
Empty states are clearly indicated when data is not yet available.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# ── Project root (src/cyberwatch/api/services.py → project root is 4 levels up)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_MODELS_DIR = _PROJECT_ROOT / "models"
_SCRIPTS_DIR = _PROJECT_ROOT / "scripts"


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _empty_state(message: str, instructions: str = "") -> dict:
    return {
        "empty_state": True,
        "message": message,
        "instructions": instructions,
        "timestamp": _utcnow(),
    }


# ─────────────────────────────────────────────────────────────────────────────
# DuckDB helper
# ─────────────────────────────────────────────────────────────────────────────

class _DuckDBClient:
    """Thin wrapper around a DuckDB connection with thread-safe queries."""

    def __init__(self, db_path: str) -> None:
        self._db_path = Path(db_path)
        self._conn = None
        self._lock = threading.Lock()

    def _connect(self):
        if self._conn is not None:
            return self._conn
        try:
            import duckdb  # type: ignore
            if self._db_path.exists():
                self._conn = duckdb.connect(str(self._db_path), read_only=True)
            else:
                # In-memory connection so we can at least report connectivity
                self._conn = duckdb.connect(":memory:")
            return self._conn
        except Exception as exc:
            logger.warning("DuckDB connect failed: %s", exc)
            return None

    def query(self, sql: str, params=None) -> list[dict]:
        with self._lock:
            conn = self._connect()
            if conn is None:
                return []
            try:
                cursor = conn.cursor()
                if params:
                    result = cursor.execute(sql, params)
                else:
                    result = cursor.execute(sql)
                cols = [d[0] for d in result.description]
                rows = [dict(zip(cols, row)) for row in result.fetchall()]
                cursor.close()
                return rows
            except Exception as exc:
                logger.warning("DuckDB query error: %s", exc)
                return []

    def ping(self) -> tuple[bool, str, float]:
        with self._lock:
            t0 = time.perf_counter()
            conn = self._connect()
            if conn is None:
                return False, "DuckDB import failed or connection error", 0.0
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT 1").fetchone()
                cursor.close()
                latency = (time.perf_counter() - t0) * 1000
                db_exists = self._db_path.exists()
                msg = f"Connected ({'db file found' if db_exists else 'in-memory fallback, db file not found'})"
                return True, msg, round(latency, 2)
            except Exception as exc:
                return False, str(exc), round((time.perf_counter() - t0) * 1000, 2)


# ─────────────────────────────────────────────────────────────────────────────
# SimulationManager
# ─────────────────────────────────────────────────────────────────────────────

class SimulationManager:
    """Manages the lifecycle of the synthetic event producer subprocess."""

    def __init__(self) -> None:
        self._process: subprocess.Popen | None = None
        self._start_time: float | None = None
        self._config: dict = {}

    # ── helpers ───────────────────────────────────────────────────────────────

    def _is_alive(self) -> bool:
        if self._process is None:
            return False
        return self._process.poll() is None

    # ── public API ────────────────────────────────────────────────────────────

    def start(self, mode: str = "synthetic", rate: int = 10, max_events: int = 1000) -> dict:
        if self._is_alive():
            return {
                "started": False,
                "message": "Simulation is already running",
                "pid": self._process.pid,  # type: ignore[union-attr]
            }

        script = _SCRIPTS_DIR / "generate_synthetic_events.py"
        if not script.exists():
            return {
                "started": False,
                "message": f"Producer script not found: {script}",
                "instructions": (
                    "Create scripts/generate_synthetic_events.py to enable simulation. "
                    "It should accept --mode, --rate, and --max-events CLI arguments."
                ),
            }

        cmd = [
            "python",
            str(script),
            "--mode", mode,
            "--rate", str(rate),
            "--max-events", str(max_events),
        ]
        try:
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(_PROJECT_ROOT),
            )
            self._start_time = time.time()
            self._config = {"mode": mode, "rate": rate, "max_events": max_events}
            logger.info("Simulation started (pid=%d)", self._process.pid)
            return {
                "started": True,
                "pid": self._process.pid,
                "mode": mode,
                "rate": rate,
                "max_events": max_events,
                "message": "Simulation producer started successfully",
            }
        except Exception as exc:
            return {"started": False, "message": f"Failed to start simulation: {exc}"}

    def stop(self) -> dict:
        if not self._is_alive():
            return {"stopped": True, "message": "No simulation was running"}
        pid = self._process.pid  # type: ignore[union-attr]
        try:
            self._process.terminate()  # type: ignore[union-attr]
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()  # type: ignore[union-attr]
            self._process = None
            self._start_time = None
            self._config = {}
            logger.info("Simulation stopped (pid=%d)", pid)
            return {"stopped": True, "pid": pid, "message": "Simulation producer stopped"}
        except Exception as exc:
            return {"stopped": False, "message": f"Error stopping simulation: {exc}"}

    def status(self) -> dict:
        alive = self._is_alive()
        result: dict[str, Any] = {"running": alive}
        if alive:
            result["pid"] = self._process.pid  # type: ignore[union-attr]
            result["config"] = self._config
            if self._start_time:
                result["uptime_seconds"] = round(time.time() - self._start_time, 1)
        else:
            result["message"] = "No simulation is currently running"
        return result


# ─────────────────────────────────────────────────────────────────────────────
# ServiceStatus
# ─────────────────────────────────────────────────────────────────────────────

class ServiceStatus:
    """Checks connectivity of all CyberWatch backend services."""

    def __init__(self, settings, duckdb_getter=None) -> None:
        self._settings = settings
        self._duckdb_getter = duckdb_getter

    def check_all(self) -> dict:
        return {
            "kafka": self._check_kafka(),
            "spark": self._check_spark(),
            "hbase": self._check_hbase(),
            "duckdb": self._check_duckdb(),
            "api": self._check_api(),
        }

    # ── individual checks ─────────────────────────────────────────────────────

    def _check_kafka(self) -> dict:
        t0 = time.perf_counter()
        try:
            from kafka import KafkaAdminClient  # type: ignore
            from kafka.errors import NoBrokersAvailable  # type: ignore
            client = KafkaAdminClient(
                bootstrap_servers=self._settings.kafka_bootstrap_servers,
                request_timeout_ms=3000,
                connections_max_idle_ms=5000,
            )
            topics = client.list_topics()
            client.close()
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "connected": True,
                "message": f"Kafka connected – {len(topics)} topic(s) found",
                "latency_ms": latency,
            }
        except ImportError:
            return {"connected": False, "message": "kafka-python not installed", "latency_ms": 0.0}
        except Exception as exc:
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "connected": False,
                "message": f"Kafka unavailable: {type(exc).__name__}: {exc}",
                "latency_ms": latency,
            }

    def _check_spark(self) -> dict:
        t0 = time.perf_counter()
        try:
            import pyspark  # type: ignore
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "connected": True,
                "message": f"PySpark {pyspark.__version__} engine ready (local[*])",
                "latency_ms": latency,
            }
        except ImportError:
            return {"connected": False, "message": "pyspark not installed", "latency_ms": 0.0}
        except Exception as exc:
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {"connected": False, "message": f"Spark error: {exc}", "latency_ms": latency}

    def _check_hbase(self) -> dict:
        t0 = time.perf_counter()
        if self._settings.hbase_fallback_mode:
            return {
                "connected": False,
                "message": (
                    "HBase is in fallback mode (HBASE_FALLBACK_MODE=true). "
                    "Using DuckDB as the primary storage backend. "
                    "Start HBase and set HBASE_FALLBACK_MODE=false to enable."
                ),
                "latency_ms": 0.0,
            }
        try:
            import happybase  # type: ignore
            conn = happybase.Connection(
                host=self._settings.hbase_host,
                port=self._settings.hbase_port,
                timeout=3000,
            )
            conn.tables()
            conn.close()
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {"connected": True, "message": "HBase connected", "latency_ms": latency}
        except ImportError:
            return {"connected": False, "message": "happybase not installed", "latency_ms": 0.0}
        except Exception as exc:
            latency = round((time.perf_counter() - t0) * 1000, 2)
            return {"connected": False, "message": f"HBase error: {exc}", "latency_ms": latency}

    def _check_duckdb(self) -> dict:
        try:
            client = self._duckdb_getter() if callable(self._duckdb_getter) else _DuckDBClient(self._settings.duckdb_path)
            ok, msg, latency = client.ping()
            return {"connected": ok, "message": msg, "latency_ms": latency}
        except Exception as exc:
            return {"connected": False, "message": f"DuckDB check error: {exc}", "latency_ms": 0.0}

    def _check_api(self) -> dict:
        return {
            "connected": True,
            "message": "Flask API is running",
            "latency_ms": 0.0,
        }


# ─────────────────────────────────────────────────────────────────────────────
# CyberWatchService
# ─────────────────────────────────────────────────────────────────────────────

class CyberWatchService:
    """
    Top-level service that coordinates data retrieval from all backends.
    Clients are lazily initialised on first use.
    """

    def __init__(self) -> None:
        from cyberwatch.config import get_settings
        self._settings = get_settings()
        self._duckdb: _DuckDBClient | None = None
        self._simulation = SimulationManager()
        self._service_status = ServiceStatus(self._settings, lambda: self.duckdb)

    # ── lazy clients ─────────────────────────────────────────────────────────

    @property
    def duckdb(self) -> _DuckDBClient:
        if self._duckdb is None:
            self._duckdb = _DuckDBClient(self._settings.duckdb_path)
        return self._duckdb

    def _hbase_available(self) -> bool:
        return not self._settings.hbase_fallback_mode

    # ── helpers ───────────────────────────────────────────────────────────────

    def _db_has_table(self, table: str) -> bool:
        rows = self.duckdb.query(
            "SELECT table_name FROM information_schema.tables WHERE table_name = ?",
            [table],
        )
        return bool(rows)

    # ── overview ─────────────────────────────────────────────────────────────

    def get_overview(self) -> dict:
        if not self._db_has_table("network_events"):
            return _empty_state(
                "No data available yet.",
                (
                    "Run the Kafka producer to ingest events, then trigger a Spark "
                    "processing job to populate the DuckDB analytics store."
                ),
            )
        try:
            rows = self.duckdb.query(
                """
                SELECT
                    COUNT(*)                                                               AS total_events,
                    COALESCE(SUM(CASE WHEN UPPER(label) = 'BENIGN' THEN 1 ELSE 0 END), 0)  AS benign_count,
                    COALESCE(SUM(CASE WHEN UPPER(label) != 'BENIGN' THEN 1 ELSE 0 END), 0) AS malicious_count,
                    MAX(timestamp)                                                        AS last_event_ts
                FROM network_events
                """
            )
            row = rows[0] if rows else {}
            total = int(row.get("total_events") or 0)
            benign = int(row.get("benign_count") or 0)
            malicious = int(row.get("malicious_count") or 0)

            # Active alerts count from alert_events or malicious count
            alert_rows = self.duckdb.query("SELECT COUNT(*) AS active_alerts FROM alert_events") if self._db_has_table("alert_events") else []
            active_alerts = int((alert_rows[0].get("active_alerts") or 0) if alert_rows else malicious)

            return {
                "total_events": total,
                "benign_count": benign,
                "malicious_count": malicious,
                "active_alerts": active_alerts,
                "processing_status": "online" if total > 0 else "idle",
                "last_updated": str(row.get("last_event_ts") or ""),
                "storage_backend": self._settings.storage_backend,
            }
        except Exception as exc:
            logger.exception("get_overview error")
            return _empty_state(f"Error querying overview: {exc}")

    # ── events ────────────────────────────────────────────────────────────────

    def get_events(
        self,
        page: int = 1,
        per_page: int = 50,
        filter_type: str | None = None,
        filter_value: str | None = None,
        sort_by: str = "timestamp",
        sort_order: str = "desc",
    ) -> dict:
        if not self._db_has_table("network_events"):
            return {
                "events": [],
                "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                **_empty_state("No events table found in DuckDB."),
            }

        allowed_sort_cols = {
            "timestamp", "src_ip", "dst_ip", "protocol", "label", "flow_duration"
        }
        sort_col = sort_by if sort_by in allowed_sort_cols else "timestamp"
        order = "DESC" if sort_order.lower() == "desc" else "ASC"

        where_clauses: list[str] = []
        params: list[Any] = []

        if filter_type and filter_value:
            col_map = {
                "label": "label",
                "src_ip": "src_ip",
                "dst_ip": "dst_ip",
                "protocol": "protocol",
            }
            col = col_map.get(filter_type)
            if col:
                where_clauses.append(f"{col} = ?")
                params.append(filter_value)

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        try:
            count_rows = self.duckdb.query(
                f"SELECT COUNT(*) AS total FROM network_events {where_sql}", params or None
            )
            total = int((count_rows[0].get("total") or 0) if count_rows else 0)
            pages = max(1, (total + per_page - 1) // per_page)
            offset = (page - 1) * per_page

            data_params = (params or []) + [per_page, offset]
            rows = self.duckdb.query(
                f"""
                SELECT * FROM network_events
                {where_sql}
                ORDER BY {sort_col} {order}
                LIMIT ? OFFSET ?
                """,
                data_params,
            )
            return {
                "events": rows,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": pages,
                },
            }
        except Exception as exc:
            logger.exception("get_events error")
            return {
                "events": [],
                "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                "error": str(exc),
            }

    def get_event_by_id(self, event_id: str) -> dict | None:
        if not self._db_has_table("network_events"):
            return None
        try:
            rows = self.duckdb.query(
                "SELECT * FROM network_events WHERE event_id = ? LIMIT 1", [event_id]
            )
            return rows[0] if rows else None
        except Exception as exc:
            logger.exception("get_event_by_id error")
            return None

    # ── alerts ────────────────────────────────────────────────────────────────

    def get_alerts(
        self,
        page: int = 1,
        per_page: int = 50,
        severity: str | None = None,
        alert_type: str | None = None,
    ) -> dict:
        if not self._db_has_table("network_events"):
            return {
                "alerts": [],
                "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                **_empty_state("No events data available yet."),
            }

        # Derive alerts from malicious events in the network_events table
        where_clauses = ["UPPER(label) != 'BENIGN'"]
        params: list[Any] = []

        if alert_type:
            where_clauses.append("label = ?")
            params.append(alert_type)

        # Severity mapping: DoS/DDoS→High, Web Attack/Brute Force→Medium, else→Low
        severity_case = """
            CASE
                WHEN label IN ('DoS', 'DDoS') THEN 'High'
                WHEN label IN ('Web Attack', 'Brute Force', 'Bot') THEN 'Medium'
                ELSE 'Low'
            END
        """
        if severity:
            where_clauses.append(f"({severity_case}) = ?")
            params.append(severity.capitalize())

        where_sql = "WHERE " + " AND ".join(where_clauses)

        try:
            count_rows = self.duckdb.query(
                f"SELECT COUNT(*) AS total FROM network_events {where_sql}",
                params or None,
            )
            total = int((count_rows[0].get("total") or 0) if count_rows else 0)
            pages = max(1, (total + per_page - 1) // per_page)
            offset = (page - 1) * per_page

            data_params = (params or []) + [per_page, offset]
            rows = self.duckdb.query(
                f"""
                SELECT
                    event_id,
                    timestamp,
                    src_ip,
                    dst_ip,
                    protocol,
                    label                  AS alert_type,
                    {severity_case}        AS severity
                FROM network_events
                {where_sql}
                ORDER BY timestamp DESC
                LIMIT ? OFFSET ?
                """,
                data_params,
            )
            return {
                "alerts": rows,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": pages,
                },
            }
        except Exception as exc:
            logger.exception("get_alerts error")
            return {
                "alerts": [],
                "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                "error": str(exc),
            }

    # ── analytics ────────────────────────────────────────────────────────────

    def get_attack_distribution(self) -> list[dict]:
        if not self._db_has_table("network_events"):
            return []
        try:
            return self.duckdb.query(
                """
                SELECT
                    label               AS attack_type,
                    COUNT(*)            AS count,
                    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
                FROM network_events
                GROUP BY label
                ORDER BY count DESC
                """
            )
        except Exception as exc:
            logger.exception("get_attack_distribution error")
            return []

    def get_protocol_distribution(self) -> list[dict]:
        if not self._db_has_table("network_events"):
            return []
        try:
            return self.duckdb.query(
                """
                SELECT
                    protocol,
                    COUNT(*)            AS count,
                    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS percentage
                FROM network_events
                GROUP BY protocol
                ORDER BY count DESC
                """
            )
        except Exception as exc:
            logger.exception("get_protocol_distribution error")
            return []

    def get_window_metrics(self, hours: int = 1) -> list[dict]:
        if not self._db_has_table("network_events"):
            return []
        try:
            return self.duckdb.query(
                """
                SELECT
                    DATE_TRUNC('minute', TRY_CAST(timestamp AS TIMESTAMP)) -
                        (EXTRACT(MINUTE FROM TRY_CAST(timestamp AS TIMESTAMP))::INT % 5) * INTERVAL '1 minute'
                                                AS window_start,
                    COUNT(*)                                                             AS total_events,
                    COALESCE(SUM(CASE WHEN UPPER(label) = 'BENIGN' THEN 1 ELSE 0 END), 0)  AS benign,
                    COALESCE(SUM(CASE WHEN UPPER(label) != 'BENIGN' THEN 1 ELSE 0 END), 0) AS malicious
                FROM network_events
                WHERE TRY_CAST(timestamp AS TIMESTAMP) IS NOT NULL
                GROUP BY 1
                ORDER BY 1 ASC
                LIMIT 40
                """
            )
        except Exception as exc:
            logger.exception("get_window_metrics error")
            return []

    # ── ML metrics ───────────────────────────────────────────────────────────

    def get_ml_metrics(self) -> dict:
        metrics_file = _MODELS_DIR / "metrics.json"
        if not metrics_file.exists():
            return _empty_state(
                "ML metrics file not found.",
                (
                    f"Train the model and save evaluation metrics to {metrics_file}. "
                    "Expected JSON keys: accuracy, precision, recall, f1_score, "
                    "confusion_matrix, class_report, trained_at."
                ),
            )
        try:
            with metrics_file.open() as fh:
                data = json.load(fh)
            return {"metrics": data, "source": str(metrics_file)}
        except Exception as exc:
            return _empty_state(f"Could not read metrics.json: {exc}")

    # ── service status ────────────────────────────────────────────────────────

    def get_service_status(self) -> dict:
        return self._service_status.check_all()

    # ── simulation ───────────────────────────────────────────────────────────

    def start_simulation(
        self, mode: str = "synthetic", rate: int = 10, max_events: int = 1000
    ) -> dict:
        return self._simulation.start(mode=mode, rate=rate, max_events=max_events)

    def stop_simulation(self) -> dict:
        return self._simulation.stop()

    def get_simulation_status(self) -> dict:
        return self._simulation.status()
