"""
CyberWatch Batch ETL Pipeline Script

Extracts, Transforms, and Loads historical network flow records into the DuckDB analytical warehouse:
1. Source: Parquet archive files (or direct CIC-IDS2017 CSV fallback)
2. Transform: Column standardization, null handling, label normalization, deduplication
3. Load: Ingests into fact_network_events table
4. Aggregate: Computes hourly traffic and threat metrics
5. Rule Evaluation: Executes anomaly detection rules to populate alert_events table
"""

import argparse
import logging
import sys
import time
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cyberwatch.detection.rules import AnomalyRules
from cyberwatch.ingestion.cleaner import DataCleaner, load_csv_files
from cyberwatch.ingestion.producer import SyntheticEventGenerator
from cyberwatch.storage.archive import ParquetArchive
from cyberwatch.storage.duckdb_repository import get_duckdb_repository

logger = logging.getLogger(__name__)


def run_etl(source_type: str = "synthetic", source_path: str = "./data/archive", max_records: int = 5000):
    print("\n" + "=" * 70)
    print("CYBERWATCH — BATCH ANALYTICAL ETL PIPELINE")
    print(f"Source Type: {source_type.upper()} | Target: DuckDB Analytical Warehouse")
    print("=" * 70)

    start_time = time.time()
    repo = get_duckdb_repository()
    rules = AnomalyRules()

    # 1. Extract
    print("\n[Step 1/4] Extracting records...")
    records = []
    if source_type == "csv":
        p = Path(source_path)
        if not p.exists() or not list(p.glob("*.csv")):
            print(f"Warning: No CSVs in {p}. Falling back to generating synthetic records.")
            source_type = "synthetic"
        else:
            df, stats = load_csv_files(p, max_rows=max_records)
            records = df.to_dict(orient="records")
            print(f"Loaded {len(records)} cleaned records from CSV directory.")

    if source_type == "parquet":
        archive = ParquetArchive(archive_dir=source_path)
        df = archive.read_events()
        if df.empty:
            print(f"No records in Parquet archive {source_path}. Falling back to synthetic records.")
            source_type = "synthetic"
        else:
            records = df.to_dict(orient="records")
            print(f"Loaded {len(records)} records from Parquet archive.")

    if source_type == "synthetic":
        print(f"Generating {max_records} synthetic network flow records...")
        generator = SyntheticEventGenerator()
        from datetime import datetime, timezone, timedelta
        base_time = datetime.now(timezone.utc)
        records = []
        for i in range(max_records):
            offset_sec = int((i / max(1, max_records)) * 7200)
            t = (base_time - timedelta(seconds=7200 - offset_sec)).isoformat()
            records.append(generator.generate_event(timestamp=t))

    # 2. Transform & Deduplicate
    print(f"\n[Step 2/4] Transforming and deduplicating {len(records)} events...")
    seen_ids = set()
    unique_records = []
    for r in records:
        fid = r.get("flow_id")
        if fid not in seen_ids:
            seen_ids.add(fid)
            unique_records.append(r)
    print(f"Unique flow events retained: {len(unique_records)}")

    # 3. Load into DuckDB
    print("\n[Step 3/4] Ingesting into DuckDB analytical warehouse...")
    n_inserted = repo.insert_events(unique_records)
    print(f"Inserted {n_inserted} records into 'fact_network_events'.")

    # 4. Anomaly Rule Evaluation & Alert Ingestion
    print("\n[Step 4/4] Evaluating anomaly rules on ingested batch...")
    all_alerts = []
    for r in unique_records:
        alerts = rules.evaluate_event(r)
        all_alerts.extend(alerts)

    n_alerts = repo.insert_alerts(all_alerts)
    print(f"Generated and persisted {n_alerts} threat alerts into 'alert_events'.")

    # Also archive to Parquet
    archive = ParquetArchive()
    arch_file = archive.write_events(unique_records)
    print(f"Archived dataset partition to: {arch_file}")

    duration = time.time() - start_time
    stats = repo.get_overview_stats()
    print("\n" + "=" * 70)
    print("ETL SUMMARY REPORT:")
    print(f"  Total Duration:       {duration:.2f} seconds")
    print(f"  Total Ingested Flows: {stats.get('total_events', 0):,}")
    print(f"  Benign Flows:         {stats.get('benign_count', 0):,} ({stats.get('benign_pct', 0)}%)")
    print(f"  Malicious Flows:      {stats.get('malicious_count', 0):,} ({stats.get('malicious_pct', 0)}%)")
    print(f"  Active Alerts:        {stats.get('active_alerts', 0):,}")
    print("=" * 70 + "\n")


def main():
    parser = argparse.ArgumentParser(description="CyberWatch Batch ETL Pipeline")
    parser.add_argument("--source", choices=["csv", "parquet", "synthetic"], default="synthetic",
                        help="Data source type")
    parser.add_argument("--source-path", default="./data/CIC-IDS2017",
                        help="Path to CSV or Parquet directory")
    parser.add_argument("--max-records", type=int, default=3000,
                        help="Maximum records to process")
    args = parser.parse_args()

    run_etl(source_type=args.source, source_path=args.source_path, max_records=args.max_records)


if __name__ == "__main__":
    main()
