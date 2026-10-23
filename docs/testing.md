# CyberWatch Testing & Verification Guide

This guide describes how to run the automated unit test suite, spark tests, integration smoke tests, and continuous verification workflows.

---

## 1. Test Suite Structure

```
tests/
├── conftest.py               # Shared pytest fixtures (raw DataFrames, clean dicts)
├── unit/
│   ├── test_cleaner.py       # Column normalization, duplicate removal, anti-leakage
│   ├── test_validator.py     # Schema validation, port range, check_feature_leakage
│   ├── test_hbase.py         # Row key hotspotting prevention, fallback storage
│   ├── test_duckdb.py        # Schema init, CRUD, analytics & aggregations
│   ├── test_anomaly_rules.py # Packet rate rules, port scan rules, severity ordering
│   └── test_api.py           # Flask REST API endpoints (health, overview, events, status)
└── integration/
    └── test_smoke.py         # End-to-end integration across services
```

---

## 2. Running Automated Unit Tests

To run all unit tests:

```bash
# In Windows PowerShell:
python -m pytest tests/unit -v --tb=short
```

Expected result:
```
tests/unit/test_anomaly_rules.py::test_rule_label_convention PASSED
tests/unit/test_anomaly_rules.py::test_port_scan_window_rule PASSED
tests/unit/test_anomaly_rules.py::test_severity_ordering PASSED
tests/unit/test_api.py::test_health_endpoint PASSED
tests/unit/test_api.py::test_overview_endpoint PASSED
tests/unit/test_api.py::test_events_endpoint PASSED
tests/unit/test_api.py::test_services_status_endpoint PASSED
tests/unit/test_api.py::test_attack_analytics_endpoint PASSED
tests/unit/test_cleaner.py::test_column_name_normalization PASSED
tests/unit/test_cleaner.py::test_infinite_values_replaced PASSED
tests/unit/test_cleaner.py::test_duplicate_removal PASSED
tests/unit/test_cleaner.py::test_label_normalization PASSED
tests/unit/test_cleaner.py::test_strict_anti_leakage_feature_selection PASSED
tests/unit/test_duckdb.py::test_duckdb_schema_initialization_and_crud PASSED
tests/unit/test_hbase.py::test_row_key_generation_and_uniqueness PASSED
tests/unit/test_hbase.py::test_row_key_hotspotting_prevention PASSED
tests/unit/test_hbase.py::test_fallback_hbase_storage PASSED
tests/unit/test_validator.py::test_valid_event_dict PASSED
tests/unit/test_validator.py::test_invalid_event_missing_fields PASSED
tests/unit/test_validator.py::test_invalid_port_range PASSED
tests/unit/test_validator.py::test_feature_leakage_detector PASSED

============================= 21 passed in 3.73s ==============================
```

---

## 3. Running End-to-End Smoke Test

The smoke test probes live connectivity to the Flask REST API, DuckDB, and operational stores:

```bash
# Ensure Flask API is running (python -m cyberwatch.api.app)
python scripts/run_smoke_test.py
```

Expected output:
```
=================================================================
CYBERWATCH — END-TO-END SYSTEM SMOKE TEST
Target Base URL: http://localhost:5000
=================================================================

[Test 1] Checking API Health (/api/health)...
  ✅ Health check passed: API online

[Test 2] Checking Component Status (/api/services/status)...
  ✅ API: REST API online
  ✅ DUCKDB: DuckDB analytical store ready
  ⚠️ HBASE: Connected to HBase (FALLBACK MODE)
  ⚠️ KAFKA: Kafka broker offline
  ✅ SPARK: Spark cluster available

[Test 3] Checking Dashboard Overview (/api/overview)...
  ✅ Overview passed: Total Events = 1,000, Active Alerts = 68

[Test 4] Checking Attack Analytics (/api/analytics/attacks)...
  ✅ Attack analytics returned 7 distinct categories

=================================================================
SMOKE TEST SUMMARY: 4/4 tests passed
=================================================================
```
