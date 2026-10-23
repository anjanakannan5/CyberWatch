"""
CyberWatch – Schema definitions.

Defines PySpark StructType schemas for Spark DataFrames/Structured Streaming,
as well as plain Python dataclasses for use outside of Spark contexts.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# ---------------------------------------------------------------------------
# PySpark schemas (imported lazily so non-Spark entry-points can still
# import this module without requiring a Spark installation on the classpath).
# ---------------------------------------------------------------------------
try:
    from pyspark.sql.types import (
        DoubleType,
        IntegerType,
        LongType,
        StringType,
        StructField,
        StructType,
        TimestampType,
    )
    _SPARK_AVAILABLE = True
except ImportError:  # pragma: no cover
    _SPARK_AVAILABLE = False


def _spark_required(fn):
    """Decorator: raises ImportError when PySpark is not available."""
    def wrapper(*args, **kwargs):
        if not _SPARK_AVAILABLE:
            raise ImportError(
                "PySpark is not installed. Install it with: pip install pyspark"
            )
        return fn(*args, **kwargs)
    return wrapper


# ── Helper: build numeric feature fields ─────────────────────────────────────

def _numeric_feature_fields(dtype) -> list:
    """Return StructField entries for all 78 CIC-IDS2017 numeric features."""
    feature_names = [
        "flow_duration", "total_fwd_packets", "total_backward_packets",
        "total_length_fwd_packets", "total_length_bwd_packets",
        "fwd_packet_length_max", "fwd_packet_length_min",
        "fwd_packet_length_mean", "fwd_packet_length_std",
        "bwd_packet_length_max", "bwd_packet_length_min",
        "bwd_packet_length_mean", "bwd_packet_length_std",
        "flow_bytes_per_s", "flow_packets_per_s",
        "flow_iat_mean", "flow_iat_std", "flow_iat_max", "flow_iat_min",
        "fwd_iat_total", "fwd_iat_mean", "fwd_iat_std",
        "fwd_iat_max", "fwd_iat_min",
        "bwd_iat_total", "bwd_iat_mean", "bwd_iat_std",
        "bwd_iat_max", "bwd_iat_min",
        "fwd_psh_flags", "bwd_psh_flags",
        "fwd_urg_flags", "bwd_urg_flags",
        "fwd_header_length", "bwd_header_length",
        "fwd_packets_per_s", "bwd_packets_per_s",
        "min_packet_length", "max_packet_length",
        "packet_length_mean", "packet_length_std", "packet_length_variance",
        "fin_flag_count", "syn_flag_count", "rst_flag_count",
        "psh_flag_count", "ack_flag_count", "urg_flag_count",
        "cwe_flag_count", "ece_flag_count",
        "down_up_ratio", "average_packet_size",
        "avg_fwd_segment_size", "avg_bwd_segment_size",
        "fwd_header_length2",
        "fwd_avg_bytes_bulk", "fwd_avg_packets_bulk", "fwd_avg_bulk_rate",
        "bwd_avg_bytes_bulk", "bwd_avg_packets_bulk", "bwd_avg_bulk_rate",
        "subflow_fwd_packets", "subflow_fwd_bytes",
        "subflow_bwd_packets", "subflow_bwd_bytes",
        "init_win_bytes_forward", "init_win_bytes_backward",
        "act_data_pkt_fwd", "min_seg_size_forward",
        "active_mean", "active_std", "active_max", "active_min",
        "idle_mean", "idle_std", "idle_max", "idle_min",
    ]
    return [StructField(name, dtype(), True) for name in feature_names]


# ── NETWORK_EVENT_SCHEMA ─────────────────────────────────────────────────────

@_spark_required
def build_network_event_schema() -> "StructType":
    """
    Full schema for a parsed CIC-IDS2017 network flow event.
    Timestamps are native TimestampType; numerics use appropriate Spark types.
    """
    return StructType(
        [
            StructField("flow_id",     StringType(),    True),
            StructField("src_ip",      StringType(),    True),
            StructField("src_port",    IntegerType(),   True),
            StructField("dst_ip",      StringType(),    True),
            StructField("dst_port",    IntegerType(),   True),
            StructField("protocol",    IntegerType(),   True),
            StructField("timestamp",   TimestampType(), True),
            StructField("label",       StringType(),    True),
        ]
        + _numeric_feature_fields(DoubleType)
    )


# ── KAFKA_EVENT_SCHEMA ───────────────────────────────────────────────────────

@_spark_required
def build_kafka_event_schema() -> "StructType":
    """
    Schema for events arriving via Kafka (JSON-serialised).
    All fields are strings or DoubleType to tolerate JSON type looseness.
    """
    return StructType(
        [
            StructField("flow_id",   StringType(), True),
            StructField("src_ip",    StringType(), True),
            StructField("src_port",  StringType(), True),
            StructField("dst_ip",    StringType(), True),
            StructField("dst_port",  StringType(), True),
            StructField("protocol",  StringType(), True),
            StructField("timestamp", StringType(), True),   # ISO-8601 string
            StructField("label",     StringType(), True),
        ]
        + _numeric_feature_fields(DoubleType)
    )


# ── WINDOW_METRICS_SCHEMA ────────────────────────────────────────────────────

@_spark_required
def build_window_metrics_schema() -> "StructType":
    """Schema for time-windowed aggregation output."""
    return StructType(
        [
            StructField("window_start",       TimestampType(), True),
            StructField("window_end",         TimestampType(), True),
            StructField("src_ip",             StringType(),    True),
            StructField("event_count",        LongType(),      True),
            StructField("attack_count",       LongType(),      True),
            StructField("benign_count",       LongType(),      True),
            StructField("unique_dst_ips",     LongType(),      True),
            StructField("unique_dst_ports",   LongType(),      True),
            StructField("avg_flow_duration",  DoubleType(),    True),
            StructField("avg_flow_bytes_per_s", DoubleType(),  True),
            StructField("max_packet_length",  DoubleType(),    True),
            StructField("total_syn_flags",    DoubleType(),    True),
            StructField("anomaly_score",      DoubleType(),    True),
        ]
    )


# ── ALERT_SCHEMA ─────────────────────────────────────────────────────────────

@_spark_required
def build_alert_schema() -> "StructType":
    """Schema for a detected security alert."""
    return StructType(
        [
            StructField("alert_id",         StringType(),    False),
            StructField("event_id",         StringType(),    True),
            StructField("src_ip",           StringType(),    True),
            StructField("dst_ip",           StringType(),    True),
            StructField("alert_type",       StringType(),    True),
            StructField("severity",         StringType(),    True),
            StructField("description",      StringType(),    True),
            StructField("timestamp",        TimestampType(), True),
            StructField("is_ml_prediction", StringType(),    True),  # "true"/"false"
            StructField("rule_name",        StringType(),    True),
            StructField("confidence",       DoubleType(),    True),
        ]
    )


# ---------------------------------------------------------------------------
# Lazy schema accessors (module-level singletons, built on first access)
# ---------------------------------------------------------------------------

class _LazySchema:
    """Descriptor that builds a Spark schema on first attribute access."""

    def __init__(self, builder):
        self._builder = builder
        self._schema = None

    def __get__(self, obj, objtype=None):
        if self._schema is None:
            self._schema = self._builder()
        return self._schema


class Schemas:
    """Namespace for all CyberWatch Spark schemas."""
    NETWORK_EVENT  = _LazySchema(build_network_event_schema)
    KAFKA_EVENT    = _LazySchema(build_kafka_event_schema)
    WINDOW_METRICS = _LazySchema(build_window_metrics_schema)
    ALERT          = _LazySchema(build_alert_schema)


# ---------------------------------------------------------------------------
# Python dataclasses (Spark-free, serialisable to JSON / HBase / DuckDB)
# ---------------------------------------------------------------------------

@dataclass
class NetworkEvent:
    """
    A single network flow event, independent of Spark.

    Numeric fields default to 0.0 so instances can be constructed partially
    during synthetic data generation.
    """

    flow_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    src_ip: str = ""
    src_port: int = 0
    dst_ip: str = ""
    dst_port: int = 0
    protocol: int = 6   # TCP default
    timestamp: datetime = field(default_factory=datetime.utcnow)
    label: str = "BENIGN"

    # Numeric features (78 columns)
    flow_duration: float = 0.0
    total_fwd_packets: float = 0.0
    total_backward_packets: float = 0.0
    total_length_fwd_packets: float = 0.0
    total_length_bwd_packets: float = 0.0
    fwd_packet_length_max: float = 0.0
    fwd_packet_length_min: float = 0.0
    fwd_packet_length_mean: float = 0.0
    fwd_packet_length_std: float = 0.0
    bwd_packet_length_max: float = 0.0
    bwd_packet_length_min: float = 0.0
    bwd_packet_length_mean: float = 0.0
    bwd_packet_length_std: float = 0.0
    flow_bytes_per_s: float = 0.0
    flow_packets_per_s: float = 0.0
    flow_iat_mean: float = 0.0
    flow_iat_std: float = 0.0
    flow_iat_max: float = 0.0
    flow_iat_min: float = 0.0
    fwd_iat_total: float = 0.0
    fwd_iat_mean: float = 0.0
    fwd_iat_std: float = 0.0
    fwd_iat_max: float = 0.0
    fwd_iat_min: float = 0.0
    bwd_iat_total: float = 0.0
    bwd_iat_mean: float = 0.0
    bwd_iat_std: float = 0.0
    bwd_iat_max: float = 0.0
    bwd_iat_min: float = 0.0
    fwd_psh_flags: float = 0.0
    bwd_psh_flags: float = 0.0
    fwd_urg_flags: float = 0.0
    bwd_urg_flags: float = 0.0
    fwd_header_length: float = 0.0
    bwd_header_length: float = 0.0
    fwd_packets_per_s: float = 0.0
    bwd_packets_per_s: float = 0.0
    min_packet_length: float = 0.0
    max_packet_length: float = 0.0
    packet_length_mean: float = 0.0
    packet_length_std: float = 0.0
    packet_length_variance: float = 0.0
    fin_flag_count: float = 0.0
    syn_flag_count: float = 0.0
    rst_flag_count: float = 0.0
    psh_flag_count: float = 0.0
    ack_flag_count: float = 0.0
    urg_flag_count: float = 0.0
    cwe_flag_count: float = 0.0
    ece_flag_count: float = 0.0
    down_up_ratio: float = 0.0
    average_packet_size: float = 0.0
    avg_fwd_segment_size: float = 0.0
    avg_bwd_segment_size: float = 0.0
    fwd_header_length2: float = 0.0
    fwd_avg_bytes_bulk: float = 0.0
    fwd_avg_packets_bulk: float = 0.0
    fwd_avg_bulk_rate: float = 0.0
    bwd_avg_bytes_bulk: float = 0.0
    bwd_avg_packets_bulk: float = 0.0
    bwd_avg_bulk_rate: float = 0.0
    subflow_fwd_packets: float = 0.0
    subflow_fwd_bytes: float = 0.0
    subflow_bwd_packets: float = 0.0
    subflow_bwd_bytes: float = 0.0
    init_win_bytes_forward: float = 0.0
    init_win_bytes_backward: float = 0.0
    act_data_pkt_fwd: float = 0.0
    min_seg_size_forward: float = 0.0
    active_mean: float = 0.0
    active_std: float = 0.0
    active_max: float = 0.0
    active_min: float = 0.0
    idle_mean: float = 0.0
    idle_std: float = 0.0
    idle_max: float = 0.0
    idle_min: float = 0.0

    def to_dict(self) -> dict:
        """Serialise to a plain dict (suitable for JSON or HBase storage)."""
        import dataclasses
        d = dataclasses.asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "NetworkEvent":
        """Deserialise from a plain dict."""
        d = d.copy()
        if isinstance(d.get("timestamp"), str):
            d["timestamp"] = datetime.fromisoformat(d["timestamp"])
        return cls(**d)


@dataclass
class Alert:
    """A security alert raised by the detection engine or ML model."""

    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_id: str = ""
    src_ip: str = ""
    dst_ip: str = ""
    alert_type: str = ""
    severity: str = "medium"          # low | medium | high | critical
    description: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    is_ml_prediction: bool = False
    rule_name: str = ""
    confidence: float = 0.0

    def to_dict(self) -> dict:
        import dataclasses
        d = dataclasses.asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Alert":
        d = d.copy()
        if isinstance(d.get("timestamp"), str):
            d["timestamp"] = datetime.fromisoformat(d["timestamp"])
        return cls(**d)
