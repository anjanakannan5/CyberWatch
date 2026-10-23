"""
CyberWatch Spark SQL Analytical Queries Module

Demonstrates:
- Creating DataFrames with explicit schemas
- Registering temporary views
- Running analytical Spark SQL queries
- Filtering, casting, sorting, grouping, aggregations, CASE WHEN, and null handling
- Producing structured results for historical and batch reporting
"""

from __future__ import annotations

import argparse
import logging
import random
from typing import Any

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.types import (
    BooleanType,
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
)

logger = logging.getLogger(__name__)

# Explicit schema definition for Spark SQL demonstration
FLOW_SCHEMA = StructType([
    StructField("flow_id", StringType(), False),
    StructField("src_ip", StringType(), False),
    StructField("src_port", IntegerType(), False),
    StructField("dst_ip", StringType(), False),
    StructField("dst_port", IntegerType(), False),
    StructField("protocol", IntegerType(), False),
    StructField("timestamp", StringType(), False),
    StructField("flow_duration", LongType(), True),
    StructField("total_fwd_packets", IntegerType(), True),
    StructField("total_bwd_packets", IntegerType(), True),
    StructField("total_fwd_bytes", LongType(), True),
    StructField("total_bwd_bytes", LongType(), True),
    StructField("flow_bytes_per_sec", DoubleType(), True),
    StructField("flow_packets_per_sec", DoubleType(), True),
    StructField("syn_flag_count", IntegerType(), True),
    StructField("fin_flag_count", IntegerType(), True),
    StructField("rst_flag_count", IntegerType(), True),
    StructField("label", StringType(), False),
    StructField("is_malicious", BooleanType(), False),
])


def create_network_events_df(spark: SparkSession, n_records: int = 5000) -> DataFrame:
    """
    Generate a synthetic dataset with known attack distributions
    and create a DataFrame using an explicit StructType schema.
    """
    labels = ["BENIGN", "DoS Hulk", "PortScan", "DDoS", "FTP-Patator", "SSH-Patator", "Bot"]
    weights = [0.70, 0.10, 0.08, 0.05, 0.03, 0.02, 0.02]
    protos = [6, 17, 1]  # TCP, UDP, ICMP
    internal_ips = [f"192.168.1.{i}" for i in range(1, 255)]
    external_ips = ["8.8.8.8", "1.1.1.1", "104.244.42.1", "142.250.190.46", "13.107.4.52"]

    rows = []
    for i in range(n_records):
        label = random.choices(labels, weights=weights, k=1)[0]
        is_mal = label != "BENIGN"
        src_ip = random.choice(internal_ips[:10] if is_mal else internal_ips)
        dst_ip = random.choice(external_ips) if not is_mal else "192.168.1.100"
        src_p = random.randint(1024, 65535)
        dst_p = 80 if label == "DoS Hulk" else (21 if "FTP" in label else (22 if "SSH" in label else random.choice([80, 443, 53, 8080])))
        proto = 6 if "DoS" in label or "Patator" in label else random.choice(protos)
        duration = random.randint(500, 2000000)
        fwd_p = random.randint(1, 50)
        bwd_p = random.randint(0, 40)
        fwd_b = fwd_p * random.randint(40, 1000)
        bwd_b = bwd_p * random.randint(40, 1200)

        # Mock ISO timestamp within the last 24 hours
        hour = random.randint(0, 23)
        minute = random.randint(0, 59)
        second = random.randint(0, 59)
        ts_str = f"2026-10-23T{hour:02d}:{minute:02d}:{second:02d}Z"

        rows.append((
            f"flow-{i:06d}",
            src_ip,
            src_p,
            dst_ip,
            dst_p,
            proto,
            ts_str,
            duration,
            fwd_p,
            bwd_p,
            fwd_b,
            bwd_b,
            float(round((fwd_b + bwd_b) / max(0.001, duration / 1e6), 2)),
            float(round((fwd_p + bwd_p) / max(0.001, duration / 1e6), 2)),
            1 if proto == 6 else 0,
            1 if proto == 6 and not is_mal else 0,
            1 if label == "PortScan" else 0,
            label,
            is_mal,
        ))

    return spark.createDataFrame(rows, schema=FLOW_SCHEMA)


def register_views(spark: SparkSession, df: DataFrame) -> None:
    """Register temporary SQL views from DataFrame."""
    df.createOrReplaceTempView("network_events")

    # Filtered views demonstrating SQL subqueries and view materialization
    spark.sql("""
        CREATE OR REPLACE TEMP VIEW malicious_events AS
        SELECT * FROM network_events WHERE is_malicious = true
    """)
    spark.sql("""
        CREATE OR REPLACE TEMP VIEW benign_events AS
        SELECT * FROM network_events WHERE is_malicious = false
    """)


def query_total_flows(spark: SparkSession) -> DataFrame:
    """SQL Query: Aggregated flow counts, distinct IPs, and total byte volume."""
    query = """
        SELECT
            COUNT(*) AS total_flows,
            COUNT(DISTINCT src_ip) AS unique_source_ips,
            COUNT(DISTINCT dst_ip) AS unique_dest_ips,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_traffic_bytes,
            ROUND(AVG(flow_duration), 2) AS avg_duration_ms,
            SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS total_attacks,
            ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS attack_percentage
        FROM network_events
    """
    return spark.sql(query)


def query_attack_distribution(spark: SparkSession) -> DataFrame:
    """SQL Query: Distribution of attack categories with percentages and traffic volumes."""
    query = """
        SELECT
            label AS attack_category,
            COUNT(*) AS flow_count,
            ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM network_events), 2) AS pct_of_total,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_bytes,
            ROUND(AVG(flow_duration), 2) AS avg_duration_ms,
            ROUND(AVG(flow_packets_per_sec), 2) AS avg_packets_per_sec
        FROM network_events
        GROUP BY label
        ORDER BY flow_count DESC
    """
    return spark.sql(query)


def query_protocol_distribution(spark: SparkSession) -> DataFrame:
    """SQL Query: Traffic volume and malicious activity breakdown by transport protocol."""
    query = """
        SELECT
            protocol,
            CASE
                WHEN protocol = 6 THEN 'TCP'
                WHEN protocol = 17 THEN 'UDP'
                WHEN protocol = 1 THEN 'ICMP'
                ELSE 'OTHER'
            END AS protocol_name,
            COUNT(*) AS total_flows,
            SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS malicious_flows,
            ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS attack_rate_pct,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_bytes
        FROM network_events
        GROUP BY protocol
        ORDER BY total_flows DESC
    """
    return spark.sql(query)


def query_suspicious_sources(spark: SparkSession, min_connections: int = 15) -> DataFrame:
    """SQL Query: Detect aggressive source IPs generating high volume or attack ratios."""
    query = f"""
        SELECT
            src_ip,
            COUNT(*) AS total_connections,
            COUNT(DISTINCT dst_ip) AS targets_contacted,
            COUNT(DISTINCT dst_port) AS target_ports_scanned,
            SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS malicious_connections,
            ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS malicious_ratio_pct,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_volume_bytes
        FROM network_events
        GROUP BY src_ip
        HAVING COUNT(*) >= {min_connections}
        ORDER BY malicious_connections DESC, total_connections DESC
    """
    return spark.sql(query)


def query_time_based_summary(spark: SparkSession) -> DataFrame:
    """SQL Query: Time-bucketed flow summary using substring hour parsing."""
    query = """
        SELECT
            SUBSTRING(timestamp, 1, 13) AS hour_bucket,
            COUNT(*) AS total_flows,
            SUM(CASE WHEN is_malicious THEN 1 ELSE 0 END) AS attacks_detected,
            ROUND(SUM(CASE WHEN is_malicious THEN 1.0 ELSE 0.0 END) / COUNT(*) * 100, 2) AS attack_rate_pct,
            SUM(total_fwd_bytes + total_bwd_bytes) AS total_bytes
        FROM network_events
        GROUP BY SUBSTRING(timestamp, 1, 13)
        ORDER BY hour_bucket ASC
    """
    return spark.sql(query)


def run_spark_sql_demo(spark_master: str = "local[*]") -> dict[str, Any]:
    """Execute complete Spark SQL query suite and return tabular summaries."""
    spark = SparkSession.builder \
        .master(spark_master) \
        .appName("CyberWatch-SparkSQL-Demo") \
        .config("spark.ui.enabled", "false") \
        .config("spark.sql.shuffle.partitions", "4") \
        .getOrCreate()

    try:
        print("\n" + "=" * 70)
        print("CYBERWATCH — SPARK SQL ANALYTICAL SUITE")
        print("=" * 70)

        # 1. Create DataFrame with explicit schema
        df = create_network_events_df(spark, n_records=5000)
        register_views(spark, df)
        print(f"Registered view 'network_events' with {df.count()} flow records.")

        results = {}

        # 2. Total flows summary
        print("\n[Query 1] Overall Traffic Summary:")
        total_df = query_total_flows(spark)
        total_df.show(truncate=False)
        results["total_flows"] = [row.asDict() for row in total_df.collect()]

        # 3. Attack distribution
        print("\n[Query 2] Attack Category Distribution:")
        attack_df = query_attack_distribution(spark)
        attack_df.show(truncate=False)
        results["attack_distribution"] = [row.asDict() for row in attack_df.collect()]

        # 4. Protocol distribution
        print("\n[Query 3] Protocol Breakdown:")
        proto_df = query_protocol_distribution(spark)
        proto_df.show(truncate=False)
        results["protocol_distribution"] = [row.asDict() for row in proto_df.collect()]

        # 5. Suspicious sources
        print("\n[Query 4] Top Suspicious Source IPs (Aggressive activity):")
        susp_df = query_suspicious_sources(spark, min_connections=20)
        susp_df.show(10, truncate=False)
        results["suspicious_sources"] = [row.asDict() for row in susp_df.collect()]

        # 6. Hourly breakdown
        print("\n[Query 5] Hourly Traffic Trends:")
        time_df = query_time_based_summary(spark)
        time_df.show(10, truncate=False)
        results["hourly_trends"] = [row.asDict() for row in time_df.collect()]

        print("\n" + "=" * 70)
        print("Spark SQL demonstration completed successfully.")
        print("=" * 70 + "\n")
        return results
    finally:
        spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CyberWatch Spark SQL Demonstration")
    parser.add_argument("--master", default="local[*]", help="Spark master URL")
    args = parser.parse_args()

    run_spark_sql_demo(spark_master=args.master)
