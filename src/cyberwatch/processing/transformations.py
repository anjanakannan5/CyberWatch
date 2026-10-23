"""
CyberWatch Shared Transformations Module

Provides shared PySpark transformation logic used consistently across:
1. Batch ETL pipeline (DuckDB analytical ingestion)
2. PySpark Structured Streaming pipeline (continuous Kafka processing)
3. Spark SQL analytical views
"""

from __future__ import annotations

import logging
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType, LongType, StringType

logger = logging.getLogger(__name__)


def normalize_label(df: DataFrame) -> DataFrame:
    """
    Standardize attack labels into canonical categories and compute `is_malicious` boolean flag.

    Canonical categories:
    - Benign
    - DoS
    - DDoS
    - PortScan
    - Brute Force
    - Bot
    - Web Attack
    - Infiltration
    - Heartbleed
    """
    # Preserve raw_label if not already present
    if "raw_label" not in df.columns and "label" in df.columns:
        df = df.withColumn("raw_label", F.col("label"))

    clean_label_expr = (
        F.when(F.col("label") == "BENIGN", "Benign")
        .when(F.col("label").isin("DoS Hulk", "DoS GoldenEye", "DoS slowloris", "DoS Slowhttptest"), "DoS")
        .when(F.col("label") == "DDoS", "DDoS")
        .when(F.col("label") == "PortScan", "PortScan")
        .when(F.col("label").isin("FTP-Patator", "SSH-Patator"), "Brute Force")
        .when(F.col("label") == "Bot", "Bot")
        .when(F.col("label").like("%Web Attack%"), "Web Attack")
        .when(F.col("label") == "Infiltration", "Infiltration")
        .when(F.col("label") == "Heartbleed", "Heartbleed")
        .otherwise("Unknown")
    )

    df = df.withColumn("attack_category", clean_label_expr)

    # Boolean is_malicious
    df = df.withColumn(
        "is_malicious",
        F.when(F.col("attack_category") != "Benign", F.lit(True)).otherwise(F.lit(False))
    )

    return df


def add_derived_features(df: DataFrame) -> DataFrame:
    """
    Compute derived forensic and traffic features from basic flow counters.
    """
    # Total bytes
    if "total_fwd_bytes" in df.columns and "total_bwd_bytes" in df.columns:
        df = df.withColumn(
            "total_bytes",
            F.coalesce(F.col("total_fwd_bytes"), F.lit(0)) + F.coalesce(F.col("total_bwd_bytes"), F.lit(0))
        )

    # Total packets
    if "total_fwd_packets" in df.columns and "total_bwd_packets" in df.columns:
        df = df.withColumn(
            "total_packets",
            F.coalesce(F.col("total_fwd_packets"), F.lit(0)) + F.coalesce(F.col("total_bwd_packets"), F.lit(0))
        )

    # Byte asymmetry ratio: fwd / (bwd + 1)
    if "total_fwd_bytes" in df.columns and "total_bwd_bytes" in df.columns:
        df = df.withColumn(
            "byte_ratio",
            F.col("total_fwd_bytes") / (F.col("total_bwd_bytes") + F.lit(1.0))
        )

    # Packet asymmetry ratio: fwd / (bwd + 1)
    if "total_fwd_packets" in df.columns and "total_bwd_packets" in df.columns:
        df = df.withColumn(
            "packet_ratio",
            F.col("total_fwd_packets") / (F.col("total_bwd_packets") + F.lit(1.0))
        )

    return df


def apply_feature_cleaning(df: DataFrame) -> DataFrame:
    """
    Clean numeric features: handle nulls, non-negative bounds, and type casting.
    """
    # Ensure protocol is integer
    if "protocol" in df.columns:
        df = df.withColumn("protocol", F.coalesce(F.col("protocol").cast(IntegerType()), F.lit(6)))

    # Ensure flow_duration is non-negative
    if "flow_duration" in df.columns:
        df = df.withColumn(
            "flow_duration",
            F.when(F.col("flow_duration") < 0, F.lit(0)).otherwise(F.col("flow_duration").cast(LongType()))
        )

    # Replace infinite/extreme rates
    for rate_col in ["flow_bytes_per_sec", "flow_packets_per_sec"]:
        if rate_col in df.columns:
            df = df.withColumn(
                rate_col,
                F.when(
                    F.col(rate_col).isNull() | (F.col(rate_col) > 1e12) | (F.col(rate_col) < 0),
                    F.lit(0.0)
                ).otherwise(F.col(rate_col).cast(DoubleType()))
            )

    return df


def apply_watermark(df: DataFrame, timestamp_col: str = "timestamp", delay: str = "10 minutes") -> DataFrame:
    """
    Parse event timestamp to timestamp type and assign watermark for streaming stateful aggregations.
    """
    df = df.withColumn(
        "event_time",
        F.to_timestamp(F.col(timestamp_col))
    )
    return df.withWatermark("event_time", delay)


def compute_window_metrics(
    df: DataFrame,
    window_duration: str = "5 minutes",
    slide_duration: str = "1 minute",
) -> DataFrame:
    """
    Calculate sliding-window traffic and threat metrics.
    Windowed over event_time.
    """
    time_col = "event_time" if "event_time" in df.columns else "timestamp"

    window_spec = F.window(F.col(time_col), window_duration, slide_duration)

    metrics_df = (
        df.groupBy(window_spec, "protocol")
        .agg(
            F.count("*").alias("total_flows"),
            F.sum(F.when(F.col("is_malicious") == True, 1).otherwise(0)).alias("malicious_flows"),
            F.sum(F.when(F.col("is_malicious") == False, 1).otherwise(0)).alias("benign_flows"),
            F.countDistinct("src_ip").alias("unique_source_ips"),
            F.countDistinct("dst_ip").alias("unique_dest_ips"),
            F.round(F.avg("flow_duration"), 2).alias("avg_flow_duration_ms"),
            F.sum(F.coalesce(F.col("total_bytes"), F.lit(0))).alias("total_volume_bytes"),
            F.round(
                F.sum(F.when(F.col("is_malicious") == True, 1).otherwise(0)) / F.count("*"), 4
            ).alias("malicious_rate"),
        )
    )

    return metrics_df
