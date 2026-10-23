"""
CyberWatch RDD Demonstration Module

Demonstrates Apache Spark RDD operations on network-flow data.
All operations execute through a real SparkContext - NOT simulated with Python lists.

Transformations (lazy, not executed until an action is called):
  - map(): transform each record
  - filter(): select records matching criteria
  - flatMap(): one-to-many transformation
  - distinct(): deduplicate
  - reduceByKey(): aggregate by key
  - sortBy(): sort records

Actions (trigger execution of the DAG):
  - count(): total record count
  - collect(): retrieve all records (bounded datasets only)
  - take(n): retrieve first n records
  - reduce(): aggregate all records
  - saveAsTextFile(): persist to disk
"""

from __future__ import annotations

import argparse
import logging
import os
import random
import time
from typing import Any

from pyspark import SparkContext, SparkConf
from pyspark.rdd import RDD
from pyspark.sql import SparkSession

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PROTOCOLS = ["TCP", "UDP", "ICMP"]
LABELS = ["BENIGN", "DDoS", "PortScan", "BruteForce", "DoS", "Infiltration"]
LABEL_WEIGHTS = [0.60, 0.15, 0.10, 0.08, 0.05, 0.02]

IP_PREFIXES = [
    "192.168.1.", "10.0.0.", "172.16.0.", "203.0.113.",
    "198.51.100.", "8.8.8.", "1.1.1.", "192.168.2.",
]


def _rand_ip(rng: random.Random, prefix: str | None = None) -> str:
    """Generate a random IPv4 address."""
    pfx = prefix if prefix else rng.choice(IP_PREFIXES)
    return f"{pfx}{rng.randint(1, 254)}"


# ---------------------------------------------------------------------------
# 1. create_sample_rdd
# ---------------------------------------------------------------------------

def create_sample_rdd(sc: SparkContext, n_records: int = 1000) -> RDD:
    """
    Create a synthetic network-flow dataset and distribute it via sc.parallelize().

    Each record is a dict representing one network flow with the following fields:
        src_ip, dst_ip, src_port, dst_port, protocol,
        bytes_fwd, bytes_bwd, packets, duration_ms, label

    sc.parallelize() slices the local list into partitions and distributes them
    across executor slots so subsequent RDD transformations run in parallel.

    Args:
        sc:        Active SparkContext.
        n_records: Number of synthetic flow records to generate.

    Returns:
        RDD[dict] - one element per network-flow record.
    """
    rng = random.Random(42)

    records: list[dict[str, Any]] = []
    for i in range(n_records):
        src_prefix = rng.choice(IP_PREFIXES[:4])   # internal
        dst_prefix = rng.choice(IP_PREFIXES[4:])   # external / public
        label = rng.choices(LABELS, weights=LABEL_WEIGHTS, k=1)[0]
        protocol = rng.choice(PROTOCOLS)

        # Make attack traffic look different from benign
        if label == "BENIGN":
            bytes_fwd = rng.randint(100, 8_000)
            bytes_bwd = rng.randint(100, 6_000)
            packets = rng.randint(1, 50)
            duration_ms = rng.randint(10, 5_000)
        elif label == "DDoS":
            bytes_fwd = rng.randint(50, 500)
            bytes_bwd = rng.randint(0, 100)
            packets = rng.randint(100, 5_000)
            duration_ms = rng.randint(1, 500)
        elif label == "PortScan":
            bytes_fwd = rng.randint(40, 200)
            bytes_bwd = rng.randint(0, 80)
            packets = rng.randint(1, 10)
            duration_ms = rng.randint(1, 200)
        else:
            bytes_fwd = rng.randint(500, 50_000)
            bytes_bwd = rng.randint(500, 20_000)
            packets = rng.randint(10, 500)
            duration_ms = rng.randint(100, 30_000)

        records.append({
            "flow_id": f"flow_{i:06d}",
            "src_ip": _rand_ip(rng, src_prefix),
            "dst_ip": _rand_ip(rng, dst_prefix),
            "src_port": rng.randint(1024, 65535),
            "dst_port": rng.choice([80, 443, 22, 23, 25, 53, 3306, 8080, 8443]),
            "protocol": protocol,
            "bytes_fwd": bytes_fwd,
            "bytes_bwd": bytes_bwd,
            "packets": packets,
            "duration_ms": duration_ms,
            "label": label,
        })

    # sc.parallelize() distributes the local Python list across Spark partitions.
    # This is the entry point for turning Python data into an RDD.
    rdd = sc.parallelize(records, numSlices=max(1, n_records // 100))
    logger.info("Created RDD with %d records across %d partitions",
                n_records, rdd.getNumPartitions())
    return rdd


# ---------------------------------------------------------------------------
# 2. demo_map_transformation
# ---------------------------------------------------------------------------

def demo_map_transformation(rdd: RDD) -> RDD:
    """
    map() Transformation — Lazy.

    map() applies a function to *every* element of the RDD and returns a new RDD
    of the same length.  It is a 1-to-1 transformation.

    No Spark jobs are submitted here; the transformation is recorded in the DAG
    and will be executed only when an action is called on the resulting RDD.

    Adds:
        total_bytes      = bytes_fwd + bytes_bwd
        bytes_per_packet = total_bytes / packets  (avoid div-by-zero)

    Args:
        rdd: Input RDD of network-flow dicts.

    Returns:
        RDD[dict] with two additional fields.
    """
    def _enrich(record: dict) -> dict:
        total = record["bytes_fwd"] + record["bytes_bwd"]
        bpp = total / record["packets"] if record["packets"] > 0 else 0.0
        return {**record, "total_bytes": total, "bytes_per_packet": round(bpp, 4)}

    return rdd.map(_enrich)


# ---------------------------------------------------------------------------
# 3. demo_filter_transformation
# ---------------------------------------------------------------------------

def demo_filter_transformation(rdd: RDD) -> RDD:
    """
    filter() Transformation — Lazy.

    filter() returns a new RDD containing only the elements for which the
    predicate function returns True.  Elements that do not match are discarded.

    Keeps records where:
        total_bytes > 10 000   OR   label != 'BENIGN'

    Requires that the RDD has already been enriched with total_bytes
    (i.e., run after demo_map_transformation).

    Args:
        rdd: RDD of enriched network-flow dicts.

    Returns:
        RDD[dict] — only suspicious or high-volume flows.
    """
    return rdd.filter(
        lambda r: r.get("total_bytes", 0) > 10_000 or r["label"] != "BENIGN"
    )


# ---------------------------------------------------------------------------
# 4. demo_flatmap_transformation
# ---------------------------------------------------------------------------

def demo_flatmap_transformation(rdd: RDD) -> RDD:
    """
    flatMap() Transformation — Lazy.

    flatMap() applies a function to every element and then *flattens* the
    resulting iterables into a single RDD.  It is a 1-to-many transformation.

    For each flow record this emits two tuples:
        (src_ip, 'outbound')
        (dst_ip, 'inbound')

    This doubles the number of RDD elements, making it useful for building
    connection graphs or counting per-IP traffic roles.

    Args:
        rdd: Input RDD of network-flow dicts.

    Returns:
        RDD[(ip: str, direction: str)] — one pair per IP involved in a flow.
    """
    def _emit_pairs(record: dict):
        yield (record["src_ip"], "outbound")
        yield (record["dst_ip"], "inbound")

    return rdd.flatMap(_emit_pairs)


# ---------------------------------------------------------------------------
# 5. demo_distinct
# ---------------------------------------------------------------------------

def demo_distinct(rdd: RDD) -> RDD:
    """
    distinct() Transformation — Lazy.

    Maps each record to its source IP and deduplicates using distinct().
    distinct() performs a shuffle to compare elements across partitions, so it
    carries a network cost proportional to the number of unique values.

    Args:
        rdd: Input RDD of network-flow dicts.

    Returns:
        RDD[str] — unique source IP addresses observed in the dataset.
    """
    return rdd.map(lambda r: r["src_ip"]).distinct()


# ---------------------------------------------------------------------------
# 6. demo_reduce_by_key
# ---------------------------------------------------------------------------

def demo_reduce_by_key(rdd: RDD) -> RDD:
    """
    reduceByKey() Transformation — Lazy.

    Maps each record to a (label, 1) key-value pair and then aggregates by key
    using the supplied binary operator.  Spark performs a *map-side combine*
    before shuffling, reducing network I/O compared to groupByKey().

    The result is one entry per unique label with its occurrence count.

    Args:
        rdd: Input RDD of network-flow dicts.

    Returns:
        RDD[(label: str, count: int)] — attack category counts.
    """
    return rdd.map(lambda r: (r["label"], 1)).reduceByKey(lambda a, b: a + b)


# ---------------------------------------------------------------------------
# 7. demo_sort_by
# ---------------------------------------------------------------------------

def demo_sort_by(rdd: RDD) -> RDD:
    """
    sortBy() Transformation — Lazy.

    Sorts the (label, count) pairs by count descending so the most frequent
    attack category appears first.

    sortBy() requires a full shuffle and is always the last wide transformation
    before collecting results.

    Args:
        rdd: RDD[(label, count)] produced by demo_reduce_by_key.

    Returns:
        RDD[(label: str, count: int)] — sorted descending by count.
    """
    return rdd.sortBy(lambda pair: pair[1], ascending=False)


# ---------------------------------------------------------------------------
# 8. demo_count_action
# ---------------------------------------------------------------------------

def demo_count_action(rdd: RDD) -> int:
    """
    count() Action — triggers DAG execution.

    Actions materialise the lazy transformation graph (DAG) into actual Spark
    jobs.  count() submits one or more Spark stages, collects the partial counts
    from each partition, and sums them on the driver.

    Returns:
        int — total number of elements in the RDD.
    """
    result = rdd.count()
    logger.info("[ACTION] count() = %d", result)
    return result


# ---------------------------------------------------------------------------
# 9. demo_take_action
# ---------------------------------------------------------------------------

def demo_take_action(rdd: RDD, n: int = 10) -> list:
    """
    take(n) Action — triggers DAG execution.

    take(n) retrieves the first *n* elements from the RDD.  Spark attempts to
    satisfy the request by scanning as few partitions as possible, making it
    more efficient than collect() for inspecting a sample.

    Args:
        rdd: Any RDD.
        n:   Number of records to retrieve.

    Returns:
        list — up to n elements from the RDD.
    """
    result = rdd.take(n)
    logger.info("[ACTION] take(%d) returned %d records", n, len(result))
    return result


# ---------------------------------------------------------------------------
# 10. demo_collect_action
# ---------------------------------------------------------------------------

def demo_collect_action(small_rdd: RDD) -> list:
    """
    collect() Action — triggers DAG execution.

    WARNING: collect() pulls ALL elements from ALL partitions back to the
    driver's JVM heap and then to Python.  Only safe on small / bounded RDDs.
    On a large dataset this will cause an OOM on the driver.

    Args:
        small_rdd: A small RDD (use .filter() or .take() first on large data).

    Returns:
        list — every element in the RDD.
    """
    result = small_rdd.collect()
    logger.info("[ACTION] collect() returned %d records", len(result))
    return result


# ---------------------------------------------------------------------------
# 11. demo_reduce_action
# ---------------------------------------------------------------------------

def demo_reduce_action(rdd: RDD) -> int:
    """
    reduce() Action — triggers DAG execution.

    reduce() applies a commutative and associative binary operator to aggregate
    all elements within each partition (map-side) and then merges the partition
    results on the driver.

    Here we sum total_bytes across all flows to get the dataset's aggregate
    byte count.

    Args:
        rdd: RDD of enriched network-flow dicts (must have 'total_bytes').

    Returns:
        int — total bytes across all flows.
    """
    total = rdd.map(lambda r: r.get("total_bytes", 0)).reduce(lambda a, b: a + b)
    logger.info("[ACTION] reduce() total_bytes = %d", total)
    return total


# ---------------------------------------------------------------------------
# Cybersecurity-specific helpers
# ---------------------------------------------------------------------------

def demo_suspicious_flow_filter(rdd: RDD) -> RDD:
    """
    Filter flows that match common attack signatures:
      - Short duration with high packet count  → DDoS / flood
      - dst_port in well-known attack targets  → PortScan / BruteForce
      - label != 'BENIGN'

    Returns:
        RDD[dict] — suspicious flows only.
    """
    attack_ports = {22, 23, 3306, 1433, 5432, 5900, 8080}
    return rdd.filter(
        lambda r: (
            r["label"] != "BENIGN"
            or r["dst_port"] in attack_ports
            or (r["packets"] > 500 and r["duration_ms"] < 1000)
        )
    )


def demo_top_attack_categories(rdd: RDD) -> list[tuple[str, int]]:
    """
    Compute attack category counts and return sorted list (action).

    Returns:
        list[(label, count)] sorted descending.
    """
    counts_rdd = demo_reduce_by_key(rdd)
    sorted_rdd = demo_sort_by(counts_rdd)
    return sorted_rdd.collect()   # action


def demo_unique_protocols(rdd: RDD) -> list[str]:
    """
    Return the distinct protocols observed in the dataset (action).

    Returns:
        list[str] — unique protocol strings.
    """
    return rdd.map(lambda r: r["protocol"]).distinct().collect()  # action


# ---------------------------------------------------------------------------
# 12. run_full_rdd_demo
# ---------------------------------------------------------------------------

def run_full_rdd_demo(
    spark_master: str = "local[*]",
    n_records: int = 1_000,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """
    Orchestrate the full RDD demonstration.

    Creates a SparkSession, builds a synthetic dataset, and executes every
    transformation / action demo in sequence, returning a summary dict.

    Args:
        spark_master: Spark master URL, e.g. 'local[*]' or 'spark://host:7077'.
        n_records:    Number of synthetic flow records to generate.
        output_dir:   If provided, persists the suspicious-flows RDD here.

    Returns:
        dict with all demo results.
    """
    spark = (
        SparkSession.builder
        .master(spark_master)
        .appName("CyberWatch-RDD-Demo")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    sc: SparkContext = spark.sparkContext

    results: dict[str, Any] = {}

    # ── Step 1: Create base RDD ──────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  CyberWatch Spark RDD Demonstration")
    print("=" * 60)
    print(f"  Spark version : {spark.version}")
    print(f"  Master        : {spark_master}")
    print(f"  Records       : {n_records:,}")
    print("=" * 60)

    t0 = time.time()
    base_rdd = create_sample_rdd(sc, n_records)

    # ── Step 2: Transformations (lazy — no jobs fired yet) ───────────────────
    enriched_rdd   = demo_map_transformation(base_rdd)      # adds total_bytes
    filtered_rdd   = demo_filter_transformation(enriched_rdd)
    flatmap_rdd    = demo_flatmap_transformation(base_rdd)
    distinct_rdd   = demo_distinct(base_rdd)
    count_by_label = demo_reduce_by_key(base_rdd)
    sorted_labels  = demo_sort_by(count_by_label)
    suspicious_rdd = demo_suspicious_flow_filter(enriched_rdd)

    # ── Step 3: Actions (each triggers DAG execution) ────────────────────────
    total_count   = demo_count_action(enriched_rdd)
    sample_10     = demo_take_action(enriched_rdd, 10)
    small_sample  = demo_collect_action(enriched_rdd.take(20) and
                                        sc.parallelize(enriched_rdd.take(20)))
    total_bytes   = demo_reduce_action(enriched_rdd)
    unique_ips    = demo_count_action(distinct_rdd)
    unique_protos = demo_unique_protocols(base_rdd)
    attack_cats   = demo_collect_action(sorted_labels)
    suspicious_n  = demo_count_action(suspicious_rdd)
    flatmap_count = demo_count_action(flatmap_rdd)

    # Persist suspicious flows if output_dir is specified
    if output_dir:
        out_path = os.path.join(output_dir, "suspicious_flows")
        suspicious_rdd.map(str).saveAsTextFile(out_path)
        print(f"\n  Suspicious flows saved to: {out_path}")

    elapsed = time.time() - t0

    # ── Summary table ─────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  RDD Demo Results")
    print("=" * 60)
    print(f"  {'Metric':<35} {'Value':>15}")
    print(f"  {'-'*35} {'-'*15}")
    print(f"  {'Total flows':<35} {total_count:>15,}")
    print(f"  {'Total bytes (all flows)':<35} {total_bytes:>15,}")
    print(f"  {'Unique source IPs':<35} {unique_ips:>15,}")
    print(f"  {'Suspicious flows':<35} {suspicious_n:>15,}")
    print(f"  {'Unique protocols':<35} {str(unique_protos):>15}")
    print(f"  {'flatMap output records':<35} {flatmap_count:>15,}")
    print(f"  {'Elapsed (s)':<35} {elapsed:>15.2f}")

    print("\n  Attack Category Distribution (sortBy count desc):")
    for label, cnt in attack_cats:
        bar = "#" * min(30, cnt * 30 // max(c for _, c in attack_cats))
        print(f"    {label:<15} {cnt:>6,}  {bar}")

    print("\n  Sample record (first of take(10)):")
    if sample_10:
        rec = sample_10[0]
        for k, v in rec.items():
            print(f"    {k:<20} {v}")

    print("=" * 60)

    results.update({
        "total_count":    total_count,
        "total_bytes":    total_bytes,
        "unique_ips":     unique_ips,
        "suspicious_n":   suspicious_n,
        "unique_protos":  unique_protos,
        "attack_cats":    attack_cats,
        "sample_10":      sample_10,
        "small_sample":   small_sample,
        "flatmap_count":  flatmap_count,
        "elapsed_sec":    round(elapsed, 3),
    })

    spark.stop()
    return results


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="CyberWatch Spark RDD Demonstration"
    )
    parser.add_argument(
        "--master", default="local[*]",
        help="Spark master URL (default: local[*])"
    )
    parser.add_argument(
        "--records", type=int, default=1_000,
        help="Number of synthetic flow records (default: 1000)"
    )
    parser.add_argument(
        "--output-dir", default=None,
        help="Directory to save suspicious-flows RDD output"
    )
    args = parser.parse_args()

    results = run_full_rdd_demo(
        spark_master=args.master,
        n_records=args.records,
        output_dir=args.output_dir,
    )

    print("\nFinal results dict keys:", list(results.keys()))
