"""
CyberWatch Schema and Event Validator

Provides validation functions for single event dictionaries and pandas DataFrames,
ensuring conformity with the CyberWatch event schema and catching data leakage.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

# Required fields in an event dictionary
REQUIRED_FIELDS = [
    "src_ip",
    "dst_ip",
    "src_port",
    "dst_port",
    "protocol",
    "timestamp",
]

# Columns that MUST NEVER be fed to ML features
LEAKAGE_COLUMNS = {
    "label",
    "is_malicious",
    "label_encoded",
    "raw_label",
    "attack_category",
    "predicted_class",
    "confidence",
    "is_synthetic",
}


@dataclass
class ValidationResult:
    """Represents the outcome of a validation operation."""
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    valid_count: int = 0
    invalid_count: int = 0


def validate_event_dict(event: dict[str, Any]) -> tuple[bool, list[str]]:
    """
    Validate a single network event dictionary.

    Args:
        event: Dictionary representing one flow event.

    Returns:
        (is_valid, errors): Tuple of boolean status and list of error messages.
    """
    errors: list[str] = []

    if not isinstance(event, dict) or not event:
        return False, ["Event is empty or not a dictionary"]

    # Check required fields
    for field_name in REQUIRED_FIELDS:
        if field_name not in event or event[field_name] is None:
            errors.append(f"Missing required field: '{field_name}'")

    # Validate IP address presence
    src_ip = event.get("src_ip")
    if src_ip is not None and (not isinstance(src_ip, str) or not src_ip.strip()):
        errors.append("Invalid 'src_ip': must be non-empty string")

    # Validate port numbers
    for port_field in ["src_port", "dst_port"]:
        port_val = event.get(port_field)
        if port_val is not None:
            try:
                p = int(port_val)
                if not (0 <= p <= 65535):
                    errors.append(f"Field '{port_field}' out of valid port range 0-65535: {p}")
            except (ValueError, TypeError):
                errors.append(f"Field '{port_field}' cannot be converted to integer: {port_val}")

    # Validate protocol
    proto_val = event.get("protocol")
    if proto_val is not None:
        try:
            proto = int(proto_val)
            if proto not in (1, 6, 17, 0, 58):  # ICMP, TCP, UDP, HOPOPT, IPv6-ICMP
                # Warning rather than hard error for rare protocols
                pass
        except (ValueError, TypeError):
            errors.append(f"Protocol is not an integer: {proto_val}")

    return len(errors) == 0, errors


def validate_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split a DataFrame into valid and invalid partitions.

    Args:
        df: Pandas DataFrame of network flow records.

    Returns:
        (valid_df, invalid_df): Tuple of valid and invalid record DataFrames.
    """
    if df.empty:
        return df.copy(), df.copy()

    # Required column presence
    missing_required = [col for col in REQUIRED_FIELDS if col not in df.columns]
    if missing_required:
        logger.warning(f"DataFrame is missing required columns: {missing_required}")
        return pd.DataFrame(), df.copy()

    # Must have non-null src_ip, dst_ip, and timestamp
    valid_mask = (
        df["src_ip"].notna()
        & (df["src_ip"] != "")
        & df["dst_ip"].notna()
        & df["timestamp"].notna()
    )

    valid_df = df[valid_mask].copy()
    invalid_df = df[~valid_mask].copy()

    return valid_df, invalid_df


def check_feature_leakage(feature_cols: list[str], label_col: str = "label") -> bool:
    """
    Verify that no target label or derived columns are present in feature columns.

    Args:
        feature_cols: List of column names selected for model training/inference.
        label_col: Target column name.

    Returns:
        True if safe (no leakage), False if leakage detected.
    """
    leaks = [c for c in feature_cols if c.lower() in LEAKAGE_COLUMNS or c.lower() == label_col.lower()]
    if leaks:
        logger.error(f"DATA LEAKAGE DETECTED! The following columns leaked into features: {leaks}")
        return False
    return True
