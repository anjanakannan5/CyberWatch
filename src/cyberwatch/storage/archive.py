"""
CyberWatch Parquet Archival Storage Module

Persists raw and replayable network event data into columnar Parquet format
partitioned by date (YYYY-MM-DD), enabling:
1. Long-term forensic event retention
2. Batch ETL pipeline reprocessing into DuckDB
3. High compression and selective column scanning
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

logger = logging.getLogger(__name__)


class ParquetArchive:
    """Manages Parquet archival files partitioned by date."""

    def __init__(self, archive_dir: str | Path = "./data/archive"):
        self.archive_dir = Path(archive_dir)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def write_events(self, events: list[dict[str, Any]], partition_date: str | None = None) -> Path:
        """Write list of event dictionaries to a partitioned Parquet file."""
        if not events:
            return self.archive_dir

        df = pd.DataFrame(events)
        return self.write_dataframe(df, partition_date=partition_date)

    def write_dataframe(self, df: pd.DataFrame, partition_date: str | None = None) -> Path:
        """Write a pandas DataFrame to a date-partitioned Parquet file."""
        date_str = partition_date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        partition_dir = self.archive_dir / f"date={date_str}"
        partition_dir.mkdir(parents=True, exist_ok=True)

        timestamp_suffix = datetime.now(timezone.utc).strftime("%H%M%S_%f")
        file_path = partition_dir / f"events_{timestamp_suffix}.parquet"

        table = pa.Table.from_pandas(df)
        pq.write_table(table, file_path, compression="SNAPPY")
        logger.info(f"Archived {len(df)} events to Parquet: {file_path}")
        return file_path

    def read_events(self, date_filter: str | None = None) -> pd.DataFrame:
        """Read archived Parquet files into a pandas DataFrame."""
        if date_filter:
            target_dir = self.archive_dir / f"date={date_filter}"
            if not target_dir.exists():
                return pd.DataFrame()
            return pd.read_parquet(target_dir)

        parquet_files = list(self.archive_dir.glob("**/*.parquet"))
        if not parquet_files:
            return pd.DataFrame()

        return pd.read_parquet(self.archive_dir)

    def list_partitions(self) -> list[str]:
        """List all available date partitions."""
        partitions = []
        for p in self.archive_dir.glob("date=*"):
            if p.is_dir():
                partitions.append(p.name.replace("date=", ""))
        return sorted(partitions)
