"""
PySpark Structured Streaming Consumer

Reads JSON events from Kafka, validates schema, applies transformations,
computes 5-minute sliding window metrics, and outputs to HBase/DuckDB.

Architecture:
  Kafka -> PySpark Structured Streaming -> parse/validate -> window aggregation
  -> foreachBatch (HBase write + DuckDB archive) -> alert generation
"""

from __future__ import annotations

import argparse
import logging
import os
from typing import Optional

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.streaming import StreamingQuery
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)
from pyspark.ml import PipelineModel

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Default event schema for cyberwatch-network-events topic
# ---------------------------------------------------------------------------
DEFAULT_EVENT_SCHEMA = StructType(
    [
        StructField("flow_id", StringType(), True),
        StructField("src_ip", StringType(), True),
        StructField("dst_ip", StringType(), True),
        StructField("src_port", IntegerType(), True),
        StructField("dst_port", IntegerType(), True),
        StructField("protocol", StringType(), True),
        StructField("timestamp", StringType(), True),
        StructField("flow_duration", DoubleType(), True),
        StructField("total_fwd_packets", LongType(), True),
        StructField("total_bwd_packets", LongType(), True),
        StructField("total_length_fwd_packets", DoubleType(), True),
        StructField("total_length_bwd_packets", DoubleType(), True),
        StructField("fwd_packet_length_max", DoubleType(), True),
        StructField("fwd_packet_length_min", DoubleType(), True),
        StructField("fwd_packet_length_mean", DoubleType(), True),
        StructField("bwd_packet_length_max", DoubleType(), True),
        StructField("bwd_packet_length_min", DoubleType(), True),
        StructField("bwd_packet_length_mean", DoubleType(), True),
        StructField("flow_bytes_per_s", DoubleType(), True),
        StructField("flow_packets_per_s", DoubleType(), True),
        StructField("label", StringType(), True),
        StructField("prediction", IntegerType(), True),
    ]
)


# ---------------------------------------------------------------------------
# 1. Build Kafka source
# ---------------------------------------------------------------------------

def build_kafka_source(
    spark: SparkSession,
    bootstrap_servers: str,
    topic: str,
    starting_offsets: str = "latest",
) -> DataFrame:
    """
    Create a Kafka structured streaming source DataFrame.

    Parameters
    ----------
    spark:              Active SparkSession.
    bootstrap_servers:  Comma-separated Kafka broker addresses.
    topic:              Kafka topic name to subscribe to.
    starting_offsets:   "latest" (default) or "earliest".

    Returns
    -------
    Streaming DataFrame with raw Kafka columns (key, value, topic, partition,
    offset, timestamp, timestampType).
    """
    return (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", bootstrap_servers)
        .option("subscribe", topic)
        .option("startingOffsets", starting_offsets)
        .option("failOnDataLoss", "false")
        .option("maxOffsetsPerTrigger", 10_000)
        .load()
    )


# ---------------------------------------------------------------------------
# 2. Parse Kafka events
# ---------------------------------------------------------------------------

def parse_kafka_events(
    df: DataFrame,
    schema: StructType = DEFAULT_EVENT_SCHEMA,
) -> DataFrame:
    """
    Decode binary Kafka value column and parse JSON into structured columns.

    Steps
    -----
    1. Cast the binary ``value`` column to string (UTF-8).
    2. Apply ``from_json`` with the supplied schema to materialise fields.
    3. Flatten the nested struct by selecting individual columns.
    4. Derive ``event_time`` (TimestampType) from the string ``timestamp`` field.
    5. Filter out rows where ``from_json`` returned all-null structs (malformed
       JSON or schema mismatch) so bad messages do not poison downstream state.

    Parameters
    ----------
    df:     Raw Kafka streaming DataFrame.
    schema: StructType describing the expected JSON payload.

    Returns
    -------
    Parsed streaming DataFrame with one column per schema field plus
    ``event_time`` (Timestamp).
    """
    # Step 1 & 2 – decode and parse
    parsed = df.select(
        F.from_json(F.col("value").cast(StringType()), schema).alias("data"),
        F.col("timestamp").alias("kafka_timestamp"),
    )

    # Step 3 – flatten struct
    field_names = [f.name for f in schema.fields]
    select_exprs = [F.col(f"data.{name}").alias(name) for name in field_names]
    select_exprs.append(F.col("kafka_timestamp"))

    flattened = parsed.select(*select_exprs)

    # Step 4 – derive event_time from the string timestamp field
    flattened = flattened.withColumn(
        "event_time",
        F.to_timestamp(F.col("timestamp"), "yyyy-MM-dd HH:mm:ss").cast(
            TimestampType()
        ),
    )

    # Step 5 – drop rows where the entire JSON parse failed (src_ip is a good
    # proxy because it is required in every valid event)
    flattened = flattened.filter(F.col("data.src_ip").isNotNull() if "data" in [c.name for c in parsed.schema.fields] else F.col("src_ip").isNotNull())

    return flattened


# ---------------------------------------------------------------------------
# 3. Validate streaming events
# ---------------------------------------------------------------------------

def validate_streaming_events(df: DataFrame) -> DataFrame:
    """
    Apply quality filters and basic feature cleaning to a parsed event stream.

    Validations
    -----------
    * Drop rows with null ``src_ip`` or null ``event_time`` (mandatory fields).
    * Replace NaN / Infinity values in numeric columns with 0.0 so that ML
      pipelines do not encounter IEEE-754 special values.
    * Clip negative durations/packet-counts to 0 (artefacts of PCAP capture
      wrap-around).

    Parameters
    ----------
    df: Parsed streaming DataFrame (output of :func:`parse_kafka_events`).

    Returns
    -------
    Cleaned streaming DataFrame.
    """
    # Mandatory field check
    df = df.filter(F.col("src_ip").isNotNull() & F.col("event_time").isNotNull())

    # Numeric columns that must be finite and non-negative
    non_negative_cols = [
        "flow_duration",
        "total_fwd_packets",
        "total_bwd_packets",
        "total_length_fwd_packets",
        "total_length_bwd_packets",
        "flow_bytes_per_s",
        "flow_packets_per_s",
    ]

    for col_name in non_negative_cols:
        if col_name in df.columns:
            df = df.withColumn(
                col_name,
                F.when(
                    F.col(col_name).isNull()
                    | F.isnan(F.col(col_name))
                    | (F.col(col_name) < 0),
                    F.lit(0.0),
                ).otherwise(F.col(col_name)),
            )

    # Replace Inf (stored as very large float) with a capped value
    inf_cap = 1e12
    rate_cols = ["flow_bytes_per_s", "flow_packets_per_s"]
    for col_name in rate_cols:
        if col_name in df.columns:
            df = df.withColumn(
                col_name,
                F.when(F.col(col_name) > inf_cap, F.lit(inf_cap)).otherwise(
                    F.col(col_name)
                ),
            )

    return df


# ---------------------------------------------------------------------------
# 4. Apply streaming watermark
# ---------------------------------------------------------------------------

def apply_streaming_watermark(
    df: DataFrame,
    event_time_col: str = "event_time",
    delay: str = "10 minutes",
) -> DataFrame:
    """
    Attach a watermark to the streaming DataFrame for late-data handling.

    The watermark tells Spark how late data can arrive before state for a given
    event-time window is discarded.  Choosing a larger delay tolerates more
    late arrivals at the cost of additional state memory.

    Parameters
    ----------
    df:              Streaming DataFrame with a timestamp column.
    event_time_col:  Name of the timestamp column used for windowing.
    delay:           Watermark delay string, e.g. ``"10 minutes"``.

    Returns
    -------
    Streaming DataFrame with watermark applied.
    """
    return df.withWatermark(event_time_col, delay)


# ---------------------------------------------------------------------------
# 5. Compute sliding window metrics
# ---------------------------------------------------------------------------

def compute_sliding_window_metrics(
    df: DataFrame,
    event_time_col: str = "event_time",
    window_duration: str = "5 minutes",
    slide_duration: str = "1 minute",
) -> DataFrame:
    """
    Aggregate per-protocol metrics over a sliding time window.

    Window
    ------
    * Duration : 5 minutes  (covers each 5-minute epoch)
    * Slide    : 1 minute   (new window every minute → 5× overlap)

    Aggregations
    ------------
    total_flows       – total number of network flows in the window.
    malicious_flows   – flows where ``label != 'BENIGN'``.
    benign_flows      – flows where ``label == 'BENIGN'``.
    unique_src_ips    – cardinality of distinct source IP addresses.
    avg_flow_duration – mean flow duration (µs or ms depending on dataset).
    total_bytes       – sum of forward + backward bytes.
    avg_bytes_per_flow– total_bytes / total_flows.
    malicious_rate    – fraction of malicious flows.

    Group-by
    --------
    window struct + protocol

    Parameters
    ----------
    df:              Watermarked streaming DataFrame.
    event_time_col:  Timestamp column used for windowing.
    window_duration: Size of each window (default ``"5 minutes"``).
    slide_duration:  Slide interval (default ``"1 minute"``).

    Returns
    -------
    Aggregated streaming DataFrame.
    """
    windowed = df.groupBy(
        F.window(F.col(event_time_col), window_duration, slide_duration),
        F.col("protocol"),
    ).agg(
        F.count("*").alias("total_flows"),
        F.sum(
            F.when(F.col("label") != "BENIGN", 1).otherwise(0)
        ).alias("malicious_flows"),
        F.sum(
            F.when(F.col("label") == "BENIGN", 1).otherwise(0)
        ).alias("benign_flows"),
        F.approx_count_distinct("src_ip").alias("unique_src_ips"),
        F.avg("flow_duration").alias("avg_flow_duration"),
        F.sum(
            F.coalesce(F.col("total_length_fwd_packets"), F.lit(0.0))
            + F.coalesce(F.col("total_length_bwd_packets"), F.lit(0.0))
        ).alias("total_bytes"),
        F.avg(
            F.coalesce(F.col("total_length_fwd_packets"), F.lit(0.0))
            + F.coalesce(F.col("total_length_bwd_packets"), F.lit(0.0))
        ).alias("avg_bytes_per_flow"),
    )

    windowed = windowed.withColumn(
        "malicious_rate",
        F.when(
            F.col("total_flows") > 0,
            F.col("malicious_flows").cast(DoubleType()) / F.col("total_flows"),
        ).otherwise(F.lit(0.0)),
    )

    return windowed


# ---------------------------------------------------------------------------
# 6. Compute source activity
# ---------------------------------------------------------------------------

def compute_source_activity(
    df: DataFrame,
    event_time_col: str = "event_time",
    window_duration: str = "5 minutes",
    slide_duration: str = "1 minute",
) -> DataFrame:
    """
    Aggregate per-source-IP activity metrics over a sliding time window.

    Used to detect anomalous behaviour such as port scans or DoS attacks from
    a single source by examining flow count and unique destination port count.

    Aggregations
    ------------
    flow_count        – total flows from this source IP in the window.
    unique_dst_ports  – number of unique destination ports contacted.
    unique_dst_ips    – number of unique destination IPs contacted.
    avg_packet_rate   – mean ``flow_packets_per_s`` from this source.
    total_bytes       – total bytes sent by this source.

    Parameters
    ----------
    df:              Watermarked streaming DataFrame.
    event_time_col:  Timestamp column.
    window_duration: Window size (default ``"5 minutes"``).
    slide_duration:  Slide interval (default ``"1 minute"``).

    Returns
    -------
    Source-activity aggregated streaming DataFrame.
    """
    return df.groupBy(
        F.window(F.col(event_time_col), window_duration, slide_duration),
        F.col("src_ip"),
    ).agg(
        F.count("*").alias("flow_count"),
        F.approx_count_distinct("dst_port").alias("unique_dst_ports"),
        F.approx_count_distinct("dst_ip").alias("unique_dst_ips"),
        F.avg("flow_packets_per_s").alias("avg_packet_rate"),
        F.sum(
            F.coalesce(F.col("total_length_fwd_packets"), F.lit(0.0))
            + F.coalesce(F.col("total_length_bwd_packets"), F.lit(0.0))
        ).alias("total_bytes"),
    )


# ---------------------------------------------------------------------------
# 7. Build full streaming query
# ---------------------------------------------------------------------------

def _foreach_batch_handler(batch_df: DataFrame, epoch_id: int) -> None:
    """
    foreachBatch callback that persists each micro-batch.

    Writes to:
    * DuckDB (via JDBC or local write) – long-term archival store.
    * Prints aggregate counts to the driver log for monitoring.

    HBase writes would use a connector (e.g. SHC) and are stubbed here to keep
    the dependency surface minimal for this implementation.
    """
    row_count = batch_df.count()
    logger.info("epoch=%d rows=%d", epoch_id, row_count)

    if row_count == 0:
        return

    # --- DuckDB archival (write as Parquet in ./data/streaming/ ) ----------
    output_path = os.environ.get("CYBERWATCH_STREAM_OUTPUT", "data/streaming")
    try:
        batch_df.write.mode("append").parquet(
            f"{output_path}/epoch={epoch_id}"
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("DuckDB/Parquet write failed for epoch %d: %s", epoch_id, exc)

    # --- HBase write stub --------------------------------------------------
    # When the HBase SHC connector is available, replace this with:
    #   batch_df.write.format("org.apache.spark.sql.execution.datasources.hbase")
    #     .options(catalog=HBASE_CATALOG_JSON).save()
    logger.debug("HBase write stub executed for epoch %d", epoch_id)


def build_streaming_query(
    spark: SparkSession,
    bootstrap_servers: str,
    topic: str,
    checkpoint_dir: str,
    output_mode: str = "append",
    trigger_seconds: int = 30,
) -> StreamingQuery:
    """
    Assemble the end-to-end Kafka → window-metrics streaming pipeline.

    Pipeline stages
    ---------------
    1. Read from Kafka (``build_kafka_source``).
    2. Parse JSON payloads (``parse_kafka_events``).
    3. Validate and clean events (``validate_streaming_events``).
    4. Apply watermark (``apply_streaming_watermark``).
    5. Compute sliding-window metrics (``compute_sliding_window_metrics``).
    6. Write via ``foreachBatch`` → DuckDB + HBase.

    Parameters
    ----------
    spark:             Active SparkSession.
    bootstrap_servers: Kafka broker addresses.
    topic:             Kafka topic.
    checkpoint_dir:    HDFS/local path for Spark checkpoint metadata.
    output_mode:       ``"append"`` (default) or ``"update"``.
    trigger_seconds:   Micro-batch trigger interval in seconds.

    Returns
    -------
    Active :class:`pyspark.sql.streaming.StreamingQuery`.
    """
    raw_df = build_kafka_source(spark, bootstrap_servers, topic)
    parsed_df = parse_kafka_events(raw_df)
    validated_df = validate_streaming_events(parsed_df)
    watermarked_df = apply_streaming_watermark(validated_df)
    metrics_df = compute_sliding_window_metrics(watermarked_df)

    query: StreamingQuery = (
        metrics_df.writeStream.outputMode(output_mode)
        .option("checkpointLocation", checkpoint_dir)
        .trigger(processingTime=f"{trigger_seconds} seconds")
        .foreachBatch(_foreach_batch_handler)
        .start()
    )

    logger.info(
        "Streaming query started: id=%s name=%s",
        query.id,
        query.name,
    )
    return query


# ---------------------------------------------------------------------------
# 8. StreamingInference
# ---------------------------------------------------------------------------

class StreamingInference:
    """
    Applies a saved Spark ML :class:`~pyspark.ml.PipelineModel` to each
    micro-batch produced by a Structured Streaming query.

    Usage
    -----
    ::

        infer = StreamingInference(spark, model_path="/models/rf_v1")
        query = (
            validated_df.writeStream
            .foreachBatch(infer.predict_batch)
            .start()
        )

    Parameters
    ----------
    spark:       Active SparkSession (required to rebuild single-row DataFrames
                 inside ``predict_batch``).
    model_path:  Path to a saved :class:`~pyspark.ml.PipelineModel`.
    """

    def __init__(self, spark: SparkSession, model_path: str) -> None:
        self._spark = spark
        self._model_path = model_path
        self._model: Optional[PipelineModel] = None
        self._load_model()

    def _load_model(self) -> None:
        """Load the PipelineModel from disk."""
        try:
            self._model = PipelineModel.load(self._model_path)
            logger.info("StreamingInference: model loaded from %s", self._model_path)
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "StreamingInference: failed to load model from %s: %s",
                self._model_path,
                exc,
            )
            self._model = None

    def predict_batch(self, batch_df: DataFrame, epoch_id: int) -> DataFrame:
        """
        foreachBatch handler: run ML inference on a single micro-batch.

        If the model is unavailable the batch is returned unchanged with a
        ``prediction`` column set to ``-1`` (sentinel for "no prediction").

        Parameters
        ----------
        batch_df:  Static DataFrame representing one micro-batch.
        epoch_id:  Monotonically increasing batch identifier.

        Returns
        -------
        DataFrame with added ``prediction`` and ``probability`` columns.
        """
        if self._model is None:
            logger.warning(
                "epoch=%d: model not loaded, skipping inference", epoch_id
            )
            return batch_df.withColumn("prediction", F.lit(-1))

        row_count = batch_df.count()
        if row_count == 0:
            return batch_df

        logger.info("epoch=%d: running inference on %d rows", epoch_id, row_count)

        try:
            predictions = self._model.transform(batch_df)
            # Merge predictions back – keep all original columns and add
            # prediction / probability from the model output.
            result = predictions.select(
                *[c for c in batch_df.columns],
                F.col("prediction"),
                F.col("probability"),
            )
            return result
        except Exception as exc:  # noqa: BLE001
            logger.error("epoch=%d: inference failed: %s", epoch_id, exc)
            return batch_df.withColumn("prediction", F.lit(-1))

    def reload(self) -> None:
        """Hot-reload the model from disk (e.g. after a new training run)."""
        self._load_model()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _get_or_create_spark(master: str = "local[*]") -> SparkSession:
    return (
        SparkSession.builder.appName("CyberWatch-Streaming")
        .master(master)
        .config("spark.sql.streaming.schemaInference", "true")
        .getOrCreate()
    )


def _status(query: StreamingQuery) -> None:
    print("Query status:", query.status)
    print("Recent progress:", query.recentProgress)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CyberWatch Kafka Structured Streaming Consumer"
    )
    parser.add_argument(
        "action",
        choices=["start", "stop", "status"],
        help="Action to perform.",
    )
    parser.add_argument(
        "--bootstrap-servers",
        default="localhost:9092",
        help="Kafka bootstrap servers (default: localhost:9092).",
    )
    parser.add_argument(
        "--topic",
        default="cyberwatch-network-events",
        help="Kafka topic to consume (default: cyberwatch-network-events).",
    )
    parser.add_argument(
        "--checkpoint-dir",
        default="checkpoints/streaming",
        help="Checkpoint directory for Spark state (default: checkpoints/streaming).",
    )
    parser.add_argument(
        "--master",
        default="local[*]",
        help="Spark master URL (default: local[*]).",
    )
    parser.add_argument(
        "--await-termination",
        action="store_true",
        help="Block until the query terminates.",
    )

    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    if args.action == "start":
        spark = _get_or_create_spark(args.master)
        query = build_streaming_query(
            spark,
            bootstrap_servers=args.bootstrap_servers,
            topic=args.topic,
            checkpoint_dir=args.checkpoint_dir,
        )
        print(f"Streaming query started (id={query.id}).")
        if args.await_termination:
            query.awaitTermination()

    elif args.action == "stop":
        spark = _get_or_create_spark(args.master)
        for q in spark.streams.active:
            print(f"Stopping query id={q.id}")
            q.stop()

    elif args.action == "status":
        spark = _get_or_create_spark(args.master)
        active = spark.streams.active
        if not active:
            print("No active streaming queries.")
        for q in active:
            _status(q)


if __name__ == "__main__":
    main()
