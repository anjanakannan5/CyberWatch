"""
Unit tests for CyberWatch data cleaner and feature engineering.
"""

import numpy as np
import pandas as pd
import pytest

from cyberwatch.ingestion.cleaner import DataCleaner, CleaningStats


@pytest.fixture
def raw_cic_sample():
    """Raw CIC-IDS2017 DataFrame fixture with leading spaces and messy numbers."""
    data = {
        " Flow ID": ["192.168.1.100-8.8.8.8-54321-53-17", "192.168.1.100-8.8.8.8-54321-53-17", "10.0.0.1-192.168.1.1-80-80-6"],
        " Source IP": ["192.168.1.100", "192.168.1.100", "10.0.0.1"],
        " Source Port": [54321, 54321, 80],
        " Destination IP": ["8.8.8.8", "8.8.8.8", "192.168.1.1"],
        " Destination Port": [53, 53, 80],
        " Protocol": [17, 17, 6],
        " Timestamp": ["7/7/2017 8:30", "7/7/2017 8:30", "7/7/2017 8:35"],
        "Flow Duration": [1000, 1000, 50000],
        "Total Fwd Packets": [2, 2, 10],
        "Total Backward Packets": [2, 2, 8],
        "Total Length of Fwd Packets": [100, 100, 1500],
        "Total Length of Bwd Packets": [200, 200, 1200],
        "Flow Bytes/s": [300000.0, 300000.0, np.inf],
        "Flow Packets/s": [4000.0, 4000.0, -np.inf],
        " Label": ["BENIGN", "BENIGN", "DoS Hulk"],
    }
    return pd.DataFrame(data)


def test_column_name_normalization(raw_cic_sample):
    cleaner = DataCleaner()
    df_norm = cleaner.normalize_columns(raw_cic_sample)

    assert "flow_id" in df_norm.columns
    assert "src_ip" in df_norm.columns
    assert "dst_ip" in df_norm.columns
    assert "label" in df_norm.columns
    # Ensure raw names with spaces are stripped
    assert " Source IP" not in df_norm.columns


def test_infinite_values_replaced(raw_cic_sample):
    cleaner = DataCleaner()
    df_norm = cleaner.normalize_columns(raw_cic_sample)
    df_clean = cleaner.clean_numeric_features(df_norm)

    rate_col = "flow_bytes_per_s" if "flow_bytes_per_s" in df_clean.columns else "flow_bytes_per_sec"
    assert not np.isinf(df_clean[rate_col]).any()


def test_duplicate_removal(raw_cic_sample):
    cleaner = DataCleaner()
    df_norm = cleaner.normalize_columns(raw_cic_sample)
    df_dedup, dups = cleaner.remove_duplicates(df_norm)

    assert dups == 1
    assert len(df_dedup) == 2


def test_label_normalization(raw_cic_sample):
    cleaner = DataCleaner()
    df_norm = cleaner.normalize_columns(raw_cic_sample)
    df_labeled = cleaner.normalize_labels(df_norm)

    assert "is_malicious" in df_labeled.columns
    assert "raw_label" in df_labeled.columns
    assert "label_encoded" in df_labeled.columns

    dos_row = df_labeled[df_labeled["raw_label"] == "DoS Hulk"].iloc[0]
    assert dos_row["is_malicious"] is True or dos_row["is_malicious"] == 1
    assert dos_row["label"] == "DoS"


def test_strict_anti_leakage_feature_selection(raw_cic_sample):
    """
    MANDATORY CRITICAL TEST:
    Verify that target labels and identifiers are strictly excluded from ML features.
    """
    cleaner = DataCleaner()
    df_clean, stats = cleaner.clean(raw_cic_sample)
    feature_df, feature_cols, non_feat_cols = cleaner.select_features(df_clean)

    for forbidden in ["label", "raw_label", "is_malicious", "attack_category", "label_encoded", "flow_id", "src_ip", "dst_ip"]:
        assert forbidden not in feature_cols, f"CRITICAL LEAKAGE: {forbidden} present in ML feature columns!"
