"""
CyberWatch – Central configuration module.

Loads all settings from environment variables (via python-dotenv) and exposes
them as a typed ``Settings`` dataclass.  A singleton accessor ``get_settings()``
is provided so that the rest of the codebase never needs to touch os.environ
directly.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root (two levels up from this file: src/cyberwatch/config.py)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env", override=False)

# Ensure PySpark uses the active Python interpreter on Windows with 8.3 short path (no spaces)
import ctypes
import sys
try:
    _buf = ctypes.create_unicode_buffer(500)
    ctypes.windll.kernel32.GetShortPathNameW(sys.executable, _buf, 500)
    _py_exec = _buf.value or sys.executable
except Exception:
    _py_exec = sys.executable

os.environ["PYSPARK_PYTHON"] = _py_exec
os.environ["PYSPARK_DRIVER_PYTHON"] = _py_exec

# Ensure Java compatibility for Apache Spark on Windows:
# Spark 3.5.x requires Java 8, 11, or 17 (Java 25 removes Subject.getSubject).
# If JAVA_HOME is unset or pointing to Java 25, automatically fall back to installed Java 8.
_current_java = os.environ.get("JAVA_HOME", "")
if not _current_java or "jdk-25" in _current_java:
    _candidate_javas = [
        Path(r"C:\Program Files\Java\jre1.8.0_491"),
        Path(r"C:\Program Files\Java\latest"),
        Path(r"C:\Program Files\Java\jdk-17"),
        Path(r"C:\Program Files\Eclipse Adoptium\jdk-17"),
    ]
    for _cj in _candidate_javas:
        if _cj.exists():
            os.environ["JAVA_HOME"] = str(_cj)
            _java_bin = str(_cj / "bin")
            if _java_bin not in os.environ.get("PATH", ""):
                os.environ["PATH"] = _java_bin + os.pathsep + os.environ.get("PATH", "")
            break


# ── Feature columns ──────────────────────────────────────────────────────────

FEATURE_COLUMNS: list[str] = [
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Fwd Packet Length Max",
    "Fwd Packet Length Min",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Bwd Packet Length Max",
    "Bwd Packet Length Min",
    "Bwd Packet Length Mean",
    "Bwd Packet Length Std",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Total",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Fwd IAT Min",
    "Bwd IAT Total",
    "Bwd IAT Mean",
    "Bwd IAT Std",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Fwd PSH Flags",
    "Bwd PSH Flags",
    "Fwd URG Flags",
    "Bwd URG Flags",
    "Fwd Header Length",
    "Bwd Header Length",
    "Fwd Packets/s",
    "Bwd Packets/s",
    "Min Packet Length",
    "Max Packet Length",
    "Packet Length Mean",
    "Packet Length Std",
    "Packet Length Variance",
    "FIN Flag Count",
    "SYN Flag Count",
    "RST Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "URG Flag Count",
    "CWE Flag Count",
    "ECE Flag Count",
    "Down/Up Ratio",
    "Average Packet Size",
    "Avg Fwd Segment Size",
    "Avg Bwd Segment Size",
    "Fwd Header Length.1",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
    "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets",
    "Subflow Fwd Bytes",
    "Subflow Bwd Packets",
    "Subflow Bwd Bytes",
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "act_data_pkt_fwd",
    "min_seg_size_forward",
    "Active Mean",
    "Active Std",
    "Active Max",
    "Active Min",
    "Idle Mean",
    "Idle Std",
    "Idle Max",
    "Idle Min",
]

LABEL_COLUMN: str = "label"

NON_FEATURE_COLUMNS: list[str] = [
    "Flow ID",
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Protocol",
    "Timestamp",
    "Label",
]

# Mapping from raw CIC-IDS2017 label strings to normalised category names.
# Note: \x96 is the Windows-1252 en-dash that appears in the original CSV files.
ATTACK_LABELS: dict[str, str] = {
    "BENIGN": "Benign",
    "DoS Hulk": "DoS",
    "PortScan": "PortScan",
    "DDoS": "DDoS",
    "DoS GoldenEye": "DoS",
    "FTP-Patator": "Brute Force",
    "SSH-Patator": "Brute Force",
    "DoS slowloris": "DoS",
    "DoS Slowhttptest": "DoS",
    "Bot": "Bot",
    "Web Attack \x96 Brute Force": "Web Attack",
    "Web Attack \x96 XSS": "Web Attack",
    "Infiltration": "Infiltration",
    "Web Attack \x96 Sql Injection": "Web Attack",
    "Heartbleed": "Heartbleed",
}


# ── Settings dataclass ───────────────────────────────────────────────────────

@dataclass
class Settings:
    """All runtime configuration for CyberWatch, loaded from environment."""

    # Kafka
    kafka_bootstrap_servers: str = field(
        default_factory=lambda: os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    )
    kafka_topic: str = field(
        default_factory=lambda: os.environ.get("KAFKA_TOPIC", "cyberwatch-network-events")
    )

    # HBase
    hbase_host: str = field(
        default_factory=lambda: os.environ.get("HBASE_HOST", "localhost")
    )
    hbase_port: int = field(
        default_factory=lambda: int(os.environ.get("HBASE_PORT", "9090"))
    )
    hbase_table: str = field(
        default_factory=lambda: os.environ.get("HBASE_TABLE", "cyberwatch:network_events")
    )
    hbase_fallback_mode: bool = field(
        default_factory=lambda: os.environ.get("HBASE_FALLBACK_MODE", "true").lower()
        in ("true", "1", "yes")
    )

    # DuckDB
    duckdb_path: str = field(
        default_factory=lambda: os.environ.get("DUCKDB_PATH", "./data/cyberwatch.duckdb")
    )

    # Spark
    spark_master: str = field(
        default_factory=lambda: os.environ.get("SPARK_MASTER", "local[*]")
    )
    spark_app_name: str = field(
        default_factory=lambda: os.environ.get("SPARK_APP_NAME", "CyberWatch")
    )

    # Paths
    dataset_dir: str = field(
        default_factory=lambda: os.environ.get("DATASET_DIR", "./data/CIC-IDS2017")
    )
    archive_dir: str = field(
        default_factory=lambda: os.environ.get("ARCHIVE_DIR", "./data/archive")
    )
    model_path: str = field(
        default_factory=lambda: os.environ.get("MODEL_PATH", "./models/cyberwatch_model")
    )
    checkpoint_dir: str = field(
        default_factory=lambda: os.environ.get("CHECKPOINT_DIR", "./data/checkpoints")
    )

    # Flask API
    flask_port: int = field(
        default_factory=lambda: int(os.environ.get("FLASK_PORT", "5000"))
    )
    flask_debug: bool = field(
        default_factory=lambda: os.environ.get("FLASK_DEBUG", "false").lower()
        in ("true", "1", "yes")
    )

    # Logging
    log_level: str = field(
        default_factory=lambda: os.environ.get("LOG_LEVEL", "INFO").upper()
    )

    # Simulator
    replay_rate: int = field(
        default_factory=lambda: int(os.environ.get("REPLAY_RATE", "100"))
    )
    max_events: int = field(
        default_factory=lambda: int(os.environ.get("MAX_EVENTS", "10000"))
    )
    synthetic_mode: bool = field(
        default_factory=lambda: os.environ.get("SYNTHETIC_MODE", "false").lower()
        in ("true", "1", "yes")
    )

    # Frontend / Integration
    api_base_url: str = field(
        default_factory=lambda: os.environ.get("API_BASE_URL", "http://localhost:5000")
    )

    # ── Derived helpers ───────────────────────────────────────────────────────

    @property
    def use_hbase(self) -> bool:
        """Return True when HBase is the active storage backend."""
        return not self.hbase_fallback_mode

    @property
    def storage_backend(self) -> str:
        """Human-readable name of the active storage backend."""
        return "hbase" if self.use_hbase else "duckdb"

    @property
    def dataset_path(self) -> Path:
        return Path(self.dataset_dir)

    @property
    def model_path_obj(self) -> Path:
        return Path(self.model_path)

    @property
    def duckdb_path_obj(self) -> Path:
        return Path(self.duckdb_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the singleton application settings (cached after first call)."""
    return Settings()
