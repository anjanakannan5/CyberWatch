"""CyberWatch Machine Learning and Model Inference Package."""

from cyberwatch.ml.features import (
    FEATURE_COLS,
    NON_FEATURE_COLS,
    build_feature_pipeline,
    filter_available_features,
    prepare_training_data,
    split_data,
)
from cyberwatch.ml.evaluate import (
    compare_models,
    evaluate_classifier,
    extract_feature_importance,
    load_metrics,
    save_metrics,
)
from cyberwatch.ml.train import (
    run_training,
    train_logistic_regression,
    train_random_forest,
)
from cyberwatch.ml.predict import ModelPredictor

__all__ = [
    "FEATURE_COLS",
    "NON_FEATURE_COLS",
    "build_feature_pipeline",
    "filter_available_features",
    "prepare_training_data",
    "split_data",
    "compare_models",
    "evaluate_classifier",
    "extract_feature_importance",
    "load_metrics",
    "save_metrics",
    "run_training",
    "train_logistic_regression",
    "train_random_forest",
    "ModelPredictor",
]
