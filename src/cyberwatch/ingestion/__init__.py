"""
CyberWatch – Data Ingestion Package.

Sub-modules:
    cleaner   – pandas-based CSV cleaning/normalisation for CIC-IDS2017 data.
    validator – Schema validation helpers (dict and DataFrame level).
    producer  – Kafka event producer for dataset replay and synthetic events.
"""

from cyberwatch.ingestion.cleaner import (  # noqa: F401
    DataCleaner,
    CleaningStats,
    load_csv_files,
    COLUMN_NAME_MAP,
    FEATURE_COLUMNS_CANONICAL,
    NON_FEATURE_COLUMNS_CANONICAL,
)
from cyberwatch.ingestion.validator import (  # noqa: F401
    ValidationResult,
    validate_event_dict,
    validate_dataframe,
    check_feature_leakage,
)

__all__ = [
    "DataCleaner",
    "CleaningStats",
    "load_csv_files",
    "COLUMN_NAME_MAP",
    "FEATURE_COLUMNS_CANONICAL",
    "NON_FEATURE_COLUMNS_CANONICAL",
    "ValidationResult",
    "validate_event_dict",
    "validate_dataframe",
    "check_feature_leakage",
]
