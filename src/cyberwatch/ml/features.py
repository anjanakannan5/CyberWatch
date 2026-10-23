"""
CyberWatch Feature Engineering Module for Spark MLlib

Prepares network flow features for machine learning:
1. Feature Selection: excludes non-feature columns (IPs, ports, timestamps, IDs, raw labels)
2. Train/Test Splitting: Performed STRICTLY BEFORE fitting any transformers to prevent data leakage
3. Transformation Pipeline:
   - VectorAssembler: gathers numeric features into dense feature vectors
   - StandardScaler: normalizes feature scales (withMean=False, withStd=True for sparse vector compatibility)
   - StringIndexer: encodes categorical string labels to numeric labelIndex
"""

from __future__ import annotations

import logging
from typing import Any

from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.feature import StandardScaler, StringIndexer, VectorAssembler
from pyspark.sql import DataFrame

logger = logging.getLogger(__name__)

# Numeric flow features suitable for ML model training (excluding IPs, ports, timestamps, IDs, labels)
FEATURE_COLS: list[str] = [
    "flow_duration",
    "total_fwd_packets",
    "total_bwd_packets",
    "total_fwd_bytes",
    "total_bwd_bytes",
    "flow_bytes_per_sec",
    "flow_packets_per_sec",
    "syn_flag_count",
    "fin_flag_count",
    "rst_flag_count",
    "psh_flag_count",
    "ack_flag_count",
]

# Forbidden non-feature columns that MUST NEVER be assembled into features
NON_FEATURE_COLS: set[str] = {
    "flow_id",
    "src_ip",
    "dst_ip",
    "src_port",
    "dst_port",
    "protocol",
    "timestamp",
    "event_time",
    "label",
    "raw_label",
    "attack_category",
    "is_malicious",
    "label_encoded",
    "is_synthetic",
    "prediction",
    "predicted_class",
}


def filter_available_features(df: DataFrame, candidate_cols: list[str] | None = None) -> list[str]:
    """Select existing numeric columns in df that are strictly in candidate_cols and not in forbidden set."""
    candidates = candidate_cols or FEATURE_COLS
    available = [
        col for col in candidates
        if col in df.columns and col.lower() not in NON_FEATURE_COLS
    ]
    return available


def split_data(
    df: DataFrame,
    train_ratio: float = 0.8,
    seed: int = 42,
) -> tuple[DataFrame, DataFrame]:
    """
    Split DataFrame into train and test sets.
    
    IMPORTANT ARCHITECTURAL REQUIREMENT:
    Data splitting MUST occur BEFORE fitting any transformer (Scalers, Indexers)
    to prevent statistical data leakage from test set into training artifacts.
    """
    logger.info(f"Splitting dataset: {train_ratio * 100:.0f}% train, {(1 - train_ratio) * 100:.0f}% test (seed={seed})")
    train_df, test_df = df.randomSplit([train_ratio, 1.0 - train_ratio], seed=seed)
    return train_df, test_df


def build_feature_pipeline(
    feature_cols: list[str],
    label_col: str = "label",
    output_features_col: str = "features",
    output_label_col: str = "labelIndex",
) -> Pipeline:
    """
    Construct Spark ML Pipeline definition (unfitted).
    """
    # 1. Verify no label leakage into feature columns
    for col in feature_cols:
        if col.lower() in NON_FEATURE_COLS or col.lower() == label_col.lower():
            raise ValueError(f"DATA LEAKAGE ERROR: Non-feature or target column '{col}' included in feature list!")

    # 2. Vector Assembler
    assembler = VectorAssembler(
        inputCols=feature_cols,
        outputCol="raw_features",
        handleInvalid="keep"
    )

    # 3. Standard Scaler
    scaler = StandardScaler(
        inputCol="raw_features",
        outputCol=output_features_col,
        withMean=False,
        withStd=True
    )

    # 4. String Indexer for label
    indexer = StringIndexer(
        inputCol=label_col,
        outputCol=output_label_col,
        handleInvalid="keep"
    )

    pipeline = Pipeline(stages=[assembler, scaler, indexer])
    return pipeline


def prepare_training_data(
    df: DataFrame,
    feature_cols: list[str] | None = None,
    label_col: str = "label",
    train_ratio: float = 0.8,
    seed: int = 42,
) -> tuple[DataFrame, DataFrame, PipelineModel, list[str]]:
    """
    Complete data preparation workflow:
    1. Select features
    2. Split train/test (anti-leakage)
    3. Fit preprocessing pipeline on TRAIN ONLY
    4. Transform train and test
    """
    usable_features = filter_available_features(df, feature_cols)
    if not usable_features:
        raise ValueError("No valid numeric feature columns found in DataFrame.")

    train_raw, test_raw = split_data(df, train_ratio=train_ratio, seed=seed)

    pipeline = build_feature_pipeline(usable_features, label_col=label_col)
    
    # Fit ONLY on train data
    logger.info("Fitting preprocessing pipeline on training partition...")
    prep_model = pipeline.fit(train_raw)

    train_prepped = prep_model.transform(train_raw)
    test_prepped = prep_model.transform(test_raw)

    return train_prepped, test_prepped, prep_model, usable_features
