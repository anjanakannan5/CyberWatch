"""
CIC-IDS2017 Data Cleaning and Validation Module

Handles:
- Column name normalisation (strip spaces, lowercase, map to canonical names)
- Missing value handling (NaN, inf, -inf)
- Malformed number handling
- Duplicate removal
- Label normalisation (maps raw labels → category, adds is_malicious + label_encoded)
- Feature selection (excludes non-feature columns from ML feature matrix)
- Rejection logging with reasons
- Record counters (CleaningStats dataclass)

Classes:
    DataCleaner    – pandas-based cleaner for batch/ETL use.
    CleaningStats  – dataclass tracking input/valid/invalid/duplicate/processed counts.

Functions:
    load_csv_files – glob-and-load helper that cleans an entire directory of CSVs.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Column name map: raw CIC-IDS2017 header → canonical snake_case name
# ---------------------------------------------------------------------------
# Key insight: the CIC-IDS2017 tool (CICFlowMeter) produces CSV headers that
# have a *leading space* on many columns (everything except "Flow Duration").
# We handle this by stripping all surrounding whitespace in normalise_columns()
# first, then applying the map on the stripped+lowercased name.
# The map below is keyed on the *already-stripped, lowercased* header text so
# it works regardless of whether the leading space is present.

COLUMN_NAME_MAP: dict[str, str] = {
    # ── Meta / non-feature columns ──────────────────────────────────────────
    "flow id":                    "flow_id",
    "source ip":                  "src_ip",
    "source port":                "src_port",
    "destination ip":             "dst_ip",
    "destination port":           "dst_port",
    "protocol":                   "protocol",
    "timestamp":                  "timestamp",
    "label":                      "label",

    # ── Duration / packet counts ────────────────────────────────────────────
    "flow duration":              "flow_duration",
    "total fwd packets":          "total_fwd_packets",
    "total backward packets":     "total_backward_packets",
    "total length of fwd packets":"total_length_fwd_packets",
    "total length of bwd packets":"total_length_bwd_packets",

    # ── Packet length stats (forward) ───────────────────────────────────────
    "fwd packet length max":      "fwd_packet_length_max",
    "fwd packet length min":      "fwd_packet_length_min",
    "fwd packet length mean":     "fwd_packet_length_mean",
    "fwd packet length std":      "fwd_packet_length_std",

    # ── Packet length stats (backward) ──────────────────────────────────────
    "bwd packet length max":      "bwd_packet_length_max",
    "bwd packet length min":      "bwd_packet_length_min",
    "bwd packet length mean":     "bwd_packet_length_mean",
    "bwd packet length std":      "bwd_packet_length_std",

    # ── Flow throughput ──────────────────────────────────────────────────────
    "flow bytes/s":               "flow_bytes_per_s",
    "flow packets/s":             "flow_packets_per_s",

    # ── Inter-arrival times (flow) ───────────────────────────────────────────
    "flow iat mean":              "flow_iat_mean",
    "flow iat std":               "flow_iat_std",
    "flow iat max":               "flow_iat_max",
    "flow iat min":               "flow_iat_min",

    # ── Inter-arrival times (forward) ────────────────────────────────────────
    "fwd iat total":              "fwd_iat_total",
    "fwd iat mean":               "fwd_iat_mean",
    "fwd iat std":                "fwd_iat_std",
    "fwd iat max":                "fwd_iat_max",
    "fwd iat min":                "fwd_iat_min",

    # ── Inter-arrival times (backward) ───────────────────────────────────────
    "bwd iat total":              "bwd_iat_total",
    "bwd iat mean":               "bwd_iat_mean",
    "bwd iat std":                "bwd_iat_std",
    "bwd iat max":                "bwd_iat_max",
    "bwd iat min":                "bwd_iat_min",

    # ── TCP flag counts ──────────────────────────────────────────────────────
    "fwd psh flags":              "fwd_psh_flags",
    "bwd psh flags":              "bwd_psh_flags",
    "fwd urg flags":              "fwd_urg_flags",
    "bwd urg flags":              "bwd_urg_flags",
    "fin flag count":             "fin_flag_count",
    "syn flag count":             "syn_flag_count",
    "rst flag count":             "rst_flag_count",
    "psh flag count":             "psh_flag_count",
    "ack flag count":             "ack_flag_count",
    "urg flag count":             "urg_flag_count",
    "cwe flag count":             "cwe_flag_count",
    "ece flag count":             "ece_flag_count",

    # ── Header lengths ───────────────────────────────────────────────────────
    "fwd header length":          "fwd_header_length",
    "bwd header length":          "bwd_header_length",
    "fwd header length.1":        "fwd_header_length2",   # duplicate col in dataset

    # ── Packet rate (unidirectional) ──────────────────────────────────────────
    "fwd packets/s":              "fwd_packets_per_s",
    "bwd packets/s":              "bwd_packets_per_s",

    # ── Global packet length stats ────────────────────────────────────────────
    "min packet length":          "min_packet_length",
    "max packet length":          "max_packet_length",
    "packet length mean":         "packet_length_mean",
    "packet length std":          "packet_length_std",
    "packet length variance":     "packet_length_variance",

    # ── Ratio / size averages ─────────────────────────────────────────────────
    "down/up ratio":              "down_up_ratio",
    "average packet size":        "average_packet_size",
    "avg fwd segment size":       "avg_fwd_segment_size",
    "avg bwd segment size":       "avg_bwd_segment_size",

    # ── Bulk transfer stats ───────────────────────────────────────────────────
    "fwd avg bytes/bulk":         "fwd_avg_bytes_bulk",
    "fwd avg packets/bulk":       "fwd_avg_packets_bulk",
    "fwd avg bulk rate":          "fwd_avg_bulk_rate",
    "bwd avg bytes/bulk":         "bwd_avg_bytes_bulk",
    "bwd avg packets/bulk":       "bwd_avg_packets_bulk",
    "bwd avg bulk rate":          "bwd_avg_bulk_rate",

    # ── Subflow stats ─────────────────────────────────────────────────────────
    "subflow fwd packets":        "subflow_fwd_packets",
    "subflow fwd bytes":          "subflow_fwd_bytes",
    "subflow bwd packets":        "subflow_bwd_packets",
    "subflow bwd bytes":          "subflow_bwd_bytes",

    # ── Window / init metrics ─────────────────────────────────────────────────
    "init_win_bytes_forward":     "init_win_bytes_forward",
    "init_win_bytes_backward":    "init_win_bytes_backward",
    "act_data_pkt_fwd":           "act_data_pkt_fwd",
    "min_seg_size_forward":       "min_seg_size_forward",

    # ── Active / idle stats ───────────────────────────────────────────────────
    "active mean":                "active_mean",
    "active std":                 "active_std",
    "active max":                 "active_max",
    "active min":                 "active_min",
    "idle mean":                  "idle_mean",
    "idle std":                   "idle_std",
    "idle max":                   "idle_max",
    "idle min":                   "idle_min",
}

# ---------------------------------------------------------------------------
# Canonical column lists (derived from COLUMN_NAME_MAP + schema knowledge)
# ---------------------------------------------------------------------------

NON_FEATURE_COLUMNS_CANONICAL: list[str] = [
    "flow_id",
    "src_ip",
    "src_port",
    "dst_ip",
    "dst_port",
    "protocol",
    "timestamp",
    "label",
    # Derived label columns – also excluded from ML feature matrix
    "raw_label",
    "is_malicious",
    "label_encoded",
]

FEATURE_COLUMNS_CANONICAL: list[str] = [
    col for col in COLUMN_NAME_MAP.values()
    if col not in NON_FEATURE_COLUMNS_CANONICAL
]

# ---------------------------------------------------------------------------
# Label normalisation map
# ---------------------------------------------------------------------------
# Note: \x96 is the Windows-1252 en-dash that appears in original CSV files.
ATTACK_LABELS: dict[str, str] = {
    "BENIGN":                          "Benign",
    "DoS Hulk":                        "DoS",
    "PortScan":                        "PortScan",
    "DDoS":                            "DDoS",
    "DoS GoldenEye":                   "DoS",
    "FTP-Patator":                     "Brute Force",
    "SSH-Patator":                     "Brute Force",
    "DoS slowloris":                   "DoS",
    "DoS Slowhttptest":                "DoS",
    "Bot":                             "Bot",
    "Web Attack \x96 Brute Force":     "Web Attack",
    "Web Attack \x96 XSS":             "Web Attack",
    "Infiltration":                    "Infiltration",
    "Web Attack \x96 Sql Injection":   "Web Attack",
    "Heartbleed":                      "Heartbleed",
    # Alternate Unicode dash variants (– en-dash U+2013)
    "Web Attack \u2013 Brute Force":   "Web Attack",
    "Web Attack \u2013 XSS":           "Web Attack",
    "Web Attack \u2013 Sql Injection":  "Web Attack",
}

# Integer encoding for label categories (preserves Benign=0 convention)
LABEL_ENCODING: dict[str, int] = {
    "Benign":       0,
    "DoS":          1,
    "DDoS":         2,
    "PortScan":     3,
    "Brute Force":  4,
    "Web Attack":   5,
    "Bot":          6,
    "Infiltration": 7,
    "Heartbleed":   8,
    "Unknown":      -1,
}

# Clipping bounds for numeric features (prevent extreme outlier distortion)
_CLIP_UPPER: float = 1e12
_CLIP_LOWER: float = -1e12


# ---------------------------------------------------------------------------
# CleaningStats dataclass
# ---------------------------------------------------------------------------

@dataclass
class CleaningStats:
    """Tracks counts and rejection details through the cleaning pipeline."""

    total_input:    int = 0
    valid:          int = 0
    invalid:        int = 0
    duplicates:     int = 0
    processed:      int = 0   # rows that pass all checks and enter the output df

    # Each entry: {"row_index": int, "reason": str, "raw_data_sample": dict}
    rejection_log: list[dict[str, Any]] = field(default_factory=list)

    def add_rejection(
        self,
        row_index: int | str,
        reason: str,
        raw_data_sample: dict | None = None,
    ) -> None:
        """Append a rejection entry to the log."""
        self.rejection_log.append(
            {
                "row_index": row_index,
                "reason": reason,
                "raw_data_sample": raw_data_sample or {},
            }
        )

    def summary(self) -> str:
        return (
            f"CleaningStats("
            f"total_input={self.total_input}, "
            f"valid={self.valid}, "
            f"invalid={self.invalid}, "
            f"duplicates={self.duplicates}, "
            f"processed={self.processed}, "
            f"rejections_logged={len(self.rejection_log)})"
        )

    def __repr__(self) -> str:  # pragma: no cover
        return self.summary()


# ---------------------------------------------------------------------------
# DataCleaner class
# ---------------------------------------------------------------------------

class DataCleaner:
    """
    Pandas-based cleaner for CIC-IDS2017 CSV data.

    Usage::

        cleaner = DataCleaner()
        df_raw = pd.read_csv("Monday-WorkingHours.pcap_ISCX.csv")
        df_clean, stats = cleaner.clean(df_raw)
        features_df, feat_cols, non_feat_cols = cleaner.select_features(df_clean)
    """

    DEFAULT_CONFIG: dict[str, Any] = {
        # Columns required to be present after normalisation
        "required_columns": ["label"],
        # How many sample values to capture in rejection log per row
        "rejection_sample_cols": 5,
        # Whether to parse the timestamp column to datetime
        "parse_timestamps": True,
        # Extreme value clipping
        "clip_upper": _CLIP_UPPER,
        "clip_lower": _CLIP_LOWER,
        # Log a warning if duplicate removal exceeds this fraction
        "duplicate_warn_threshold": 0.05,
    }

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self.config: dict[str, Any] = {**self.DEFAULT_CONFIG, **(config or {})}
        logger.debug("DataCleaner initialised with config: %s", self.config)

    # ------------------------------------------------------------------
    # Step 1 – Column normalisation
    # ------------------------------------------------------------------

    def normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalise column names:
        1. Strip leading/trailing whitespace from all column names.
        2. Lower-case everything.
        3. Apply COLUMN_NAME_MAP to map CIC-IDS2017 names → canonical snake_case.
        4. Any remaining unmapped names: replace spaces with underscores.

        Returns a DataFrame with renamed columns (does NOT modify in place).
        """
        df = df.copy()

        new_names: list[str] = []
        for raw in df.columns:
            stripped = str(raw).strip().lower()
            if stripped in COLUMN_NAME_MAP:
                new_names.append(COLUMN_NAME_MAP[stripped])
            else:
                # Fallback: snake_case-ify
                fallback = re.sub(r"\s+", "_", stripped)
                new_names.append(fallback)
                logger.debug("Unmapped column %r → %r (fallback)", raw, fallback)

        df.columns = new_names  # type: ignore[assignment]
        logger.debug("Columns after normalisation: %s", list(df.columns))
        return df

    # ------------------------------------------------------------------
    # Step 2 – Schema validation
    # ------------------------------------------------------------------

    def validate_schema(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, list[str]]:
        """
        Check that required columns exist in the DataFrame.

        Returns:
            (df_unchanged, list_of_missing_columns)
        """
        required: list[str] = self.config["required_columns"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            logger.warning("Required columns missing after normalisation: %s", missing)
        else:
            logger.debug("Schema validation passed; all required columns present.")
        return df, missing

    # ------------------------------------------------------------------
    # Step 3 – Numeric feature cleaning
    # ------------------------------------------------------------------

    def clean_numeric_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        For every column that appears in FEATURE_COLUMNS_CANONICAL and is present
        in *df*:

        1. Coerce to numeric (non-parseable values → NaN).
        2. Replace ±inf with NaN.
        3. Fill NaN with 0.
        4. Clip values to [clip_lower, clip_upper].

        Non-feature columns are left untouched.
        """
        df = df.copy()
        feature_cols_present = [
            c for c in FEATURE_COLUMNS_CANONICAL if c in df.columns
        ]

        clip_lo: float = self.config["clip_lower"]
        clip_hi: float = self.config["clip_upper"]

        for col in feature_cols_present:
            # Coerce to numeric
            df[col] = pd.to_numeric(df[col], errors="coerce")
            # Replace inf/-inf
            df[col] = df[col].replace([np.inf, -np.inf], np.nan)
            # Count NaN before fill for logging
            nan_count = int(df[col].isna().sum())
            if nan_count:
                logger.debug("Column %r: filling %d NaN values with 0.", col, nan_count)
            df[col] = df[col].fillna(0.0)
            # Clip extremes
            df[col] = df[col].clip(lower=clip_lo, upper=clip_hi)

        logger.debug(
            "Numeric cleaning complete – processed %d feature columns.",
            len(feature_cols_present),
        )
        return df

    # ------------------------------------------------------------------
    # Step 4 – Label normalisation
    # ------------------------------------------------------------------

    def normalize_labels(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalise the 'label' column.

        Actions:
        - Strip whitespace from raw label strings.
        - Preserve the original label in 'raw_label'.
        - Map via ATTACK_LABELS to normalised category string (in 'label').
        - Unknown labels map to 'Unknown' and are logged as warnings.
        - Add 'is_malicious' (bool): True for any non-Benign label.
        - Add 'label_encoded' (int): integer code from LABEL_ENCODING.
        """
        if "label" not in df.columns:
            logger.warning("'label' column not found; skipping label normalisation.")
            return df

        df = df.copy()

        # Preserve raw labels
        df["raw_label"] = df["label"].astype(str).str.strip()

        # Normalise
        def _map_label(raw: str) -> str:
            # Try exact match first (handles en-dash variants)
            if raw in ATTACK_LABELS:
                return ATTACK_LABELS[raw]
            # Try stripped uppercase for BENIGN variants
            upper = raw.upper().strip()
            if upper == "BENIGN":
                return "Benign"
            logger.warning("Unknown label encountered: %r → 'Unknown'", raw)
            return "Unknown"

        df["label"] = df["raw_label"].apply(_map_label)

        # is_malicious flag
        df["is_malicious"] = df["label"] != "Benign"

        # Integer encoding
        df["label_encoded"] = df["label"].map(LABEL_ENCODING).fillna(-1).astype(int)

        label_dist = df["label"].value_counts().to_dict()
        logger.info("Label distribution after normalisation: %s", label_dist)
        return df

    # ------------------------------------------------------------------
    # Step 5 – Duplicate removal
    # ------------------------------------------------------------------

    def remove_duplicates(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, int]:
        """
        Detect and remove fully-duplicate rows.

        Returns:
            (deduplicated_df, number_of_duplicates_removed)
        """
        before = len(df)
        df = df.drop_duplicates()
        duplicates_removed = before - len(df)

        if duplicates_removed:
            fraction = duplicates_removed / max(before, 1)
            if fraction > self.config["duplicate_warn_threshold"]:
                logger.warning(
                    "High duplicate rate: %d / %d rows removed (%.1f%%).",
                    duplicates_removed,
                    before,
                    fraction * 100,
                )
            else:
                logger.info(
                    "Removed %d duplicate rows (%.2f%%).",
                    duplicates_removed,
                    fraction * 100,
                )
        else:
            logger.debug("No duplicate rows found.")

        return df, duplicates_removed

    # ------------------------------------------------------------------
    # Step 6 – Timestamp parsing
    # ------------------------------------------------------------------

    def parse_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Parse the 'timestamp' column to pandas datetime (UTC-aware where possible).

        Falls back gracefully if parsing fails; leaves the column as-is in that case.
        """
        if "timestamp" not in df.columns:
            logger.debug("No 'timestamp' column present; skipping timestamp parsing.")
            return df

        df = df.copy()
        original_dtype = df["timestamp"].dtype

        try:
            df["timestamp"] = pd.to_datetime(df["timestamp"], infer_datetime_format=True)
            logger.debug(
                "Timestamp column parsed to datetime (was %s).", original_dtype
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning(
                "Timestamp parsing failed (%s); column left as %s.", exc, original_dtype
            )

        return df

    # ------------------------------------------------------------------
    # Step 7 – Feature selection
    # ------------------------------------------------------------------

    def select_features(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, list[str], list[str]]:
        """
        Separate ML feature columns from non-feature / metadata columns.

        Returns:
            (features_df, feature_cols, non_feature_cols)

        IMPORTANT: label columns are NEVER placed in feature_cols to prevent
        label leakage into the ML feature matrix.
        """
        present_cols = set(df.columns)
        non_feature_cols = [c for c in NON_FEATURE_COLUMNS_CANONICAL if c in present_cols]
        feature_cols = [
            c for c in df.columns
            if c not in set(NON_FEATURE_COLUMNS_CANONICAL)
        ]

        # Safety guard: explicitly exclude any column whose name contains 'label'
        label_leakers = [c for c in feature_cols if "label" in c.lower()]
        if label_leakers:
            logger.error(
                "Label leakage detected – removing from feature set: %s", label_leakers
            )
            feature_cols = [c for c in feature_cols if c not in label_leakers]

        check_feature_leakage_simple(feature_cols, "label")
        features_df = df[feature_cols].copy()

        logger.debug(
            "Feature selection: %d features, %d non-feature columns.",
            len(feature_cols),
            len(non_feature_cols),
        )
        return features_df, feature_cols, non_feature_cols

    # ------------------------------------------------------------------
    # Full pipeline
    # ------------------------------------------------------------------

    def clean(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, CleaningStats]:
        """
        Run the full cleaning pipeline on a raw DataFrame.

        Pipeline:
            1. normalize_columns
            2. validate_schema  → log rows with required columns missing
            3. remove_duplicates
            4. clean_numeric_features
            5. normalize_labels
            6. parse_timestamps  (if config["parse_timestamps"] is True)

        Returns:
            (cleaned_df, CleaningStats)
        """
        stats = CleaningStats(total_input=len(df))
        logger.info("Starting cleaning pipeline on %d input rows.", stats.total_input)

        # ── Step 1: Normalise column names ───────────────────────────────────
        df = self.normalize_columns(df)

        # ── Step 2: Schema validation ────────────────────────────────────────
        df, missing_cols = self.validate_schema(df)
        if missing_cols:
            # We can still proceed but log a rejection for the whole batch
            stats.add_rejection(
                row_index="BATCH",
                reason=f"Missing required columns: {missing_cols}",
            )
            # Treat entire batch as invalid if 'label' is missing
            if "label" in missing_cols:
                stats.invalid = stats.total_input
                logger.error(
                    "'label' column absent – entire batch marked invalid. "
                    "Returning empty DataFrame."
                )
                return pd.DataFrame(), stats

        # ── Step 3: Remove duplicates ────────────────────────────────────────
        df, n_dups = self.remove_duplicates(df)
        stats.duplicates = n_dups
        stats.invalid += n_dups  # duplicates count as removed/invalid for stats

        # ── Step 4: Clean numeric features ───────────────────────────────────
        df = self.clean_numeric_features(df)

        # ── Step 5: Normalise labels ─────────────────────────────────────────
        df = self.normalize_labels(df)

        # ── Step 6: Parse timestamps ─────────────────────────────────────────
        if self.config["parse_timestamps"]:
            df = self.parse_timestamps(df)

        # ── Finalise stats ───────────────────────────────────────────────────
        stats.processed = len(df)
        stats.valid = stats.processed
        # Any rows lost for reasons other than duplicates counted as invalid
        non_dup_invalid = stats.total_input - n_dups - stats.processed
        if non_dup_invalid > 0:
            stats.invalid += non_dup_invalid

        logger.info("Cleaning pipeline complete. %s", stats.summary())
        return df, stats


# ---------------------------------------------------------------------------
# Module-level label-leakage guard (used internally by DataCleaner)
# ---------------------------------------------------------------------------

def check_feature_leakage_simple(feature_cols: list[str], label_col: str) -> bool:
    """Return True if label_col is NOT in feature_cols (i.e. no leakage)."""
    if label_col in feature_cols:
        raise ValueError(
            f"Label leakage detected: '{label_col}' is in the feature column list. "
            "Remove it before training."
        )
    return True


# ---------------------------------------------------------------------------
# load_csv_files – glob-and-load helper
# ---------------------------------------------------------------------------

def load_csv_files(
    directory: str | Path,
    max_files: int | None = None,
    max_rows: int | None = None,
    cleaner: DataCleaner | None = None,
    encoding: str = "utf-8",
    low_memory: bool = False,
) -> tuple[pd.DataFrame, CleaningStats]:
    """
    Glob all CSV files in *directory*, load each with pandas, normalise
    column names on load, concatenate, clean, and return.

    Args:
        directory:   Path to a directory containing CIC-IDS2017 CSV files.
        max_files:   If set, only load at most this many CSV files.
        max_rows:    If set, truncate the concatenated DataFrame to this many rows.
        cleaner:     Optional pre-configured DataCleaner instance.  A default
                     instance is created if not provided.
        encoding:    File encoding (default 'utf-8'; try 'latin-1' if needed).
        low_memory:  Passed to pd.read_csv for mixed-type column handling.

    Returns:
        (cleaned_df, CleaningStats)

    Raises:
        FileNotFoundError: if *directory* does not exist.
        ValueError:        if no CSV files are found.
    """
    directory = Path(directory)
    if not directory.exists():
        raise FileNotFoundError(f"Dataset directory not found: {directory}")

    csv_files = sorted(directory.glob("*.csv"))
    if not csv_files:
        # Also try recursive
        csv_files = sorted(directory.rglob("*.csv"))

    if not csv_files:
        raise ValueError(f"No CSV files found in: {directory}")

    if max_files is not None:
        csv_files = csv_files[:max_files]

    logger.info(
        "Found %d CSV file(s) in %s%s.",
        len(csv_files),
        directory,
        f" (max_files={max_files})" if max_files else "",
    )

    if cleaner is None:
        cleaner = DataCleaner()

    frames: list[pd.DataFrame] = []
    aggregate_stats = CleaningStats()

    for csv_path in csv_files:
        logger.info("Loading: %s", csv_path.name)
        try:
            raw_df = pd.read_csv(
                csv_path,
                encoding=encoding,
                low_memory=low_memory,
            )
        except UnicodeDecodeError:
            logger.warning(
                "%s: UTF-8 decode failed, retrying with latin-1.", csv_path.name
            )
            try:
                raw_df = pd.read_csv(
                    csv_path,
                    encoding="latin-1",
                    low_memory=low_memory,
                )
            except Exception as exc:
                logger.error("Failed to load %s: %s", csv_path.name, exc)
                aggregate_stats.add_rejection(
                    row_index="FILE",
                    reason=f"Could not load {csv_path.name}: {exc}",
                )
                continue
        except Exception as exc:
            logger.error("Failed to load %s: %s", csv_path.name, exc)
            aggregate_stats.add_rejection(
                row_index="FILE",
                reason=f"Could not load {csv_path.name}: {exc}",
            )
            continue

        logger.info("  → Loaded %d rows from %s.", len(raw_df), csv_path.name)
        aggregate_stats.total_input += len(raw_df)

        # Normalise columns on load (so we can track per-file)
        raw_df = cleaner.normalize_columns(raw_df)
        frames.append(raw_df)

    if not frames:
        logger.error("No data frames loaded successfully.")
        return pd.DataFrame(), aggregate_stats

    combined = pd.concat(frames, ignore_index=True)
    logger.info("Combined DataFrame: %d rows from %d file(s).", len(combined), len(frames))

    if max_rows is not None and len(combined) > max_rows:
        combined = combined.iloc[:max_rows].copy()
        logger.info("Truncated to max_rows=%d.", max_rows)

    # Run cleaning pipeline (columns already normalised, so skip step 1 duplicate)
    # We call the individual steps manually to avoid double-normalisation.
    cleaned, file_stats = cleaner.clean(combined)

    # Merge per-file stats into aggregate
    aggregate_stats.valid      = file_stats.valid
    aggregate_stats.invalid    += file_stats.invalid
    aggregate_stats.duplicates = file_stats.duplicates
    aggregate_stats.processed  = file_stats.processed
    aggregate_stats.rejection_log.extend(file_stats.rejection_log)

    logger.info("load_csv_files complete. %s", aggregate_stats.summary())
    return cleaned, aggregate_stats
