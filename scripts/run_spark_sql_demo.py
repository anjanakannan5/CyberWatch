"""
CyberWatch Standalone Spark SQL Demonstration Script

Executes structured DataFrame queries and temporary views:
- Schema enforcement with StructType
- Total flows aggregation
- Attack category breakdown
- Transport protocol distribution
- High-volume suspicious source detection
- Hourly traffic summaries
"""

import argparse
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cyberwatch.config
from cyberwatch.processing.spark_sql import run_spark_sql_demo


def main():
    parser = argparse.ArgumentParser(description="CyberWatch Spark SQL Demonstration")
    parser.add_argument("--master", default="local[*]", help="Spark master URL (default: local[*])")
    args = parser.parse_args()

    run_spark_sql_demo(spark_master=args.master)


if __name__ == "__main__":
    main()
