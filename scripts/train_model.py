"""
CyberWatch ML Model Training Entry Script

Trains LogisticRegression and RandomForest models on network flow data using PySpark MLlib.
"""

import argparse
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cyberwatch.config
from cyberwatch.ml.train import run_training


def main():
    parser = argparse.ArgumentParser(description="Train CyberWatch Spark MLlib Classifier")
    parser.add_argument("--dataset-dir", default=None, help="Directory containing CIC-IDS2017 CSV files")
    parser.add_argument("--model-output", default="./models/cyberwatch_model", help="Path to save trained model")
    parser.add_argument("--metrics-output", default="./models/metrics.json", help="Path to save evaluation metrics")
    parser.add_argument("--master", default="local[*]", help="Spark master URL")
    parser.add_argument("--sample-records", type=int, default=3000, help="Number of records to generate if CSVs not found")
    args = parser.parse_args()

    run_training(
        dataset_dir=args.dataset_dir,
        model_output_dir=args.model_output,
        metrics_output_path=args.metrics_output,
        spark_master=args.master,
        sample_records=args.sample_records,
    )


if __name__ == "__main__":
    main()
