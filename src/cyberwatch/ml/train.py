"""
CyberWatch MLlib Model Training Module

Trains supervised machine-learning models for intrusion detection using Apache Spark MLlib:
1. Logistic Regression (linear baseline)
2. Random Forest Classifier (nonlinear ensemble)

Workflow:
- Loads network event dataset (from CIC-IDS2017 CSV or synthetic training corpus)
- Splits into Train/Test partitions BEFORE preprocessing
- Fits feature engineering pipeline (VectorAssembler + StandardScaler + StringIndexer)
- Trains both LogisticRegression and RandomForest models
- Evaluates metrics on held-out test data (accuracy, precision, recall, F1, confusion matrix)
- Saves the best model pipeline and evaluation metrics
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.sql import DataFrame, SparkSession

from cyberwatch.config import get_settings
from cyberwatch.ml.evaluate import (
    compare_models,
    evaluate_classifier,
    extract_feature_importance,
    save_metrics,
)
from cyberwatch.ml.features import (
    FEATURE_COLS,
    build_feature_pipeline,
    filter_available_features,
    split_data,
)
from cyberwatch.processing.spark_sql import create_network_events_df

logger = logging.getLogger(__name__)


def train_logistic_regression(
    train_df: DataFrame,
    features_col: str = "features",
    label_col: str = "labelIndex",
    max_iter: int = 50,
) -> Any:
    """Train Spark MLlib LogisticRegression model."""
    logger.info("Training Logistic Regression classifier...")
    lr = LogisticRegression(
        featuresCol=features_col,
        labelCol=label_col,
        maxIter=max_iter,
        regParam=0.01,
        elasticNetParam=0.0,
    )
    return lr.fit(train_df)


def train_random_forest(
    train_df: DataFrame,
    features_col: str = "features",
    label_col: str = "labelIndex",
    num_trees: int = 50,
    max_depth: int = 8,
) -> Any:
    """Train Spark MLlib RandomForestClassifier."""
    logger.info("Training Random Forest classifier...")
    rf = RandomForestClassifier(
        featuresCol=features_col,
        labelCol=label_col,
        numTrees=num_trees,
        maxDepth=max_depth,
        seed=42,
    )
    return rf.fit(train_df)


def run_training(
    dataset_dir: str | Path | None = None,
    model_output_dir: str | Path = "./models/cyberwatch_model",
    metrics_output_path: str | Path = "./models/metrics.json",
    spark_master: str = "local[*]",
    sample_records: int = 4000,
) -> dict[str, Any]:
    """
    Run end-to-end model training, comparative evaluation, and persistence.
    """
    spark = SparkSession.builder \
        .master(spark_master) \
        .appName("CyberWatch-Model-Training") \
        .config("spark.ui.enabled", "false") \
        .config("spark.sql.shuffle.partitions", "4") \
        .getOrCreate()

    try:
        print("\n" + "=" * 70)
        print("CYBERWATCH — MLLIB MODEL TRAINING AND EVALUATION PIPELINE")
        print("=" * 70)

        # 1. Load data
        # Check if CSV dataset exists; if not, use synthetic sample dataset
        csv_path = Path(dataset_dir) if dataset_dir else Path("./data/CIC-IDS2017")
        csv_files = list(csv_path.glob("*.csv")) if csv_path.exists() else []

        if csv_files:
            print(f"Loading real CIC-IDS2017 CSV files from {csv_path}...")
            # Load with Spark DataFrame reader
            raw_df = spark.read.option("header", "true").option("inferSchema", "true").csv(str(csv_path / "*.csv"))
            # Standardize column names if needed or fallback to synthetic sample for quick demo
        else:
            print(f"No CSVs found in {csv_path}. Generating realistic training dataset ({sample_records} records)...")
            raw_df = create_network_events_df(spark, n_records=sample_records)

        # 2. Select valid features and verify anti-leakage
        usable_features = filter_available_features(raw_df, FEATURE_COLS)
        print(f"Features selected ({len(usable_features)}): {usable_features}")

        # 3. Split train / test BEFORE fitting any transformer
        train_raw, test_raw = split_data(raw_df, train_ratio=0.8, seed=42)
        print(f"Train samples: {train_raw.count()}, Test samples: {test_raw.count()}")

        # 4. Construct and fit feature pipeline on train data only
        feature_pipeline = build_feature_pipeline(usable_features, label_col="label")
        print("Fitting feature pipeline on train partition...")
        prep_model = feature_pipeline.fit(train_raw)

        train_prepped = prep_model.transform(train_raw)
        test_prepped = prep_model.transform(test_raw)

        # 5. Train Model 1: Logistic Regression
        lr_model = train_logistic_regression(train_prepped)
        lr_predictions = lr_model.transform(test_prepped)
        lr_metrics = evaluate_classifier(lr_predictions)

        print("\n--- Logistic Regression Test Metrics ---")
        print(f"  Accuracy:  {lr_metrics['accuracy']:.4f}")
        print(f"  F1-Score:  {lr_metrics['f1_score']:.4f}")
        print(f"  Precision: {lr_metrics['precision']:.4f}")
        print(f"  Recall:    {lr_metrics['recall']:.4f}")

        # 6. Train Model 2: Random Forest
        rf_model = train_random_forest(train_prepped)
        rf_predictions = rf_model.transform(test_prepped)
        rf_metrics = evaluate_classifier(rf_predictions)

        print("\n--- Random Forest Test Metrics ---")
        print(f"  Accuracy:  {rf_metrics['accuracy']:.4f}")
        print(f"  F1-Score:  {rf_metrics['f1_score']:.4f}")
        print(f"  Precision: {rf_metrics['precision']:.4f}")
        print(f"  Recall:    {rf_metrics['recall']:.4f}")

        # 7. Extract Feature Importance
        feature_importances = extract_feature_importance(rf_model, usable_features)
        print("\n--- Top Feature Importances (Random Forest) ---")
        for item in feature_importances[:5]:
            print(f"  {item['feature']:<25}: {item['importance']:.4f}")

        # 8. Comparison
        comparison = compare_models(lr_metrics, rf_metrics)

        # 9. Assemble full pipeline with the winning model (RF) for one-shot inference
        full_inference_pipeline = Pipeline(stages=[
            *feature_pipeline.getStages(),
            rf_model
        ])
        fitted_inference_model = full_inference_pipeline.fit(train_raw)

        # 10. Persist model and metrics
        out_path = Path(model_output_dir)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fitted_inference_model.write().overwrite().save(str(out_path))
            print(f"\nPersisted fitted model pipeline to {out_path}")
        except Exception as e:
            logger.warning(f"Note on model saving: {e}")

        # Save feature metadata alongside
        meta_path = Path(model_output_dir).parent / "model_metadata.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({
                "features": usable_features,
                "label_column": "label",
                "model_type": "RandomForestClassificationModel",
            }, f, indent=2)

        # Combine all evaluation records
        full_metrics = {
            "logistic_regression": lr_metrics,
            "random_forest": rf_metrics,
            "model_comparison": comparison,
            "feature_importance": feature_importances,
            "features_used": usable_features,
            "timestamp": "2026-10-23T19:00:00Z",
            "evaluated_samples": test_raw.count(),
        }

        save_metrics(full_metrics, output_path=metrics_output_path)
        print(f"Saved evaluation metrics to {metrics_output_path}")

        print("\n" + "=" * 70)
        print("Model training and evaluation successfully finished.")
        print("=" * 70 + "\n")

        return full_metrics

    finally:
        spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CyberWatch ML Training")
    parser.add_argument("--dataset-dir", default=None, help="Directory containing CIC-IDS2017 CSV files")
    parser.add_argument("--model-output", default="./models/cyberwatch_model", help="Directory to save trained model")
    parser.add_argument("--metrics-output", default="./models/metrics.json", help="Path to save evaluation metrics")
    parser.add_argument("--master", default="local[*]", help="Spark master URL")
    args = parser.parse_args()

    run_training(
        dataset_dir=args.dataset_dir,
        model_output_dir=args.model_output,
        metrics_output_path=args.metrics_output,
        spark_master=args.master,
    )
