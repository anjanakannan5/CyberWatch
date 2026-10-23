"""
CyberWatch Standalone Spark RDD Demonstration Script

Executes explicit Spark RDD transformations and actions:
- Transformations: parallelize(), map(), filter(), flatMap(), distinct(), reduceByKey(), sortBy()
- Actions: count(), take(), collect(), reduce()
"""

import argparse
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cyberwatch.config  # Configures JAVA_HOME for Spark
from cyberwatch.processing.rdd_examples import run_full_rdd_demo


def main():
    parser = argparse.ArgumentParser(description="CyberWatch Spark RDD Demonstration")
    parser.add_argument("--master", default="local[*]", help="Spark master URL (default: local[*])")
    parser.add_argument("--records", type=int, default=1000, help="Number of records for RDD demo")
    args = parser.parse_args()

    run_full_rdd_demo(spark_master=args.master)


if __name__ == "__main__":
    main()
