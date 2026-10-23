"""
CyberWatch ML Model Inference Module

Loads saved Spark ML model pipeline and evaluates network events:
- Micro-batch prediction (compatible with Structured Streaming `foreachBatch`)
- Single-event prediction for REST API queries
- Extracts prediction label and confidence score
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from pyspark.ml import PipelineModel
from pyspark.sql import DataFrame, SparkSession

logger = logging.getLogger(__name__)


class ModelPredictor:
    """
    Singleton wrapper for loading and executing inference using a trained Spark ML Pipeline.
    """

    _instance: ModelPredictor | None = None

    def __init__(self, model_path: str | Path = "./models/cyberwatch_model"):
        self.model_path = Path(model_path)
        self.model: PipelineModel | None = None
        self.metadata: dict[str, Any] = {}
        self.is_loaded = False
        self._load_metadata()

    @classmethod
    def get_instance(cls, model_path: str | Path = "./models/cyberwatch_model") -> ModelPredictor:
        if cls._instance is None:
            cls._instance = cls(model_path=model_path)
        return cls._instance

    def _load_metadata(self) -> None:
        meta_file = self.model_path.parent / "model_metadata.json"
        if meta_file.exists():
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
            except Exception as e:
                logger.warning(f"Failed to read model metadata: {e}")

    def load_model(self, spark: SparkSession) -> bool:
        """Load Spark ML PipelineModel from disk."""
        if not self.model_path.exists():
            logger.warning(f"Model path {self.model_path} does not exist. Train model first.")
            return False

        try:
            logger.info(f"Loading Spark ML model from {self.model_path}...")
            self.model = PipelineModel.load(str(self.model_path))
            self.is_loaded = True
            logger.info("Spark ML model loaded successfully.")
            return True
        except Exception as e:
            logger.error(f"Error loading model from {self.model_path}: {e}")
            self.is_loaded = False
            return False

    def predict_batch(self, df: DataFrame) -> DataFrame:
        """
        Run inference on a Spark DataFrame.
        """
        if not self.is_loaded or self.model is None:
            logger.debug("Model not loaded; skipping inference on batch.")
            return df

        try:
            predictions = self.model.transform(df)
            return predictions
        except Exception as e:
            logger.error(f"Batch prediction error: {e}")
            return df

    def predict_event_heuristic(self, event: dict[str, Any]) -> dict[str, Any]:
        """
        Lightweight fallback prediction heuristic when SparkContext is not active.
        """
        total_bytes = float(event.get("total_fwd_bytes", 0) or 0) + float(event.get("total_bwd_bytes", 0) or 0)
        packets_per_sec = float(event.get("flow_packets_per_sec", 0) or 0)
        dst_port = int(event.get("dst_port", 0) or 0)
        rst_flags = int(event.get("rst_flag_count", 0) or 0)

        # Baseline heuristic
        if packets_per_sec > 10000 or (dst_port in (80, 443) and total_bytes > 500000):
            return {
                "predicted_class": "DoS",
                "is_malicious": True,
                "confidence": 0.88,
                "model_used": "HeuristicBaseline",
            }
        elif rst_flags > 0 and packets_per_sec > 500:
            return {
                "predicted_class": "PortScan",
                "is_malicious": True,
                "confidence": 0.82,
                "model_used": "HeuristicBaseline",
            }

        return {
            "predicted_class": "Benign",
            "is_malicious": False,
            "confidence": 0.94,
            "model_used": "HeuristicBaseline",
        }
