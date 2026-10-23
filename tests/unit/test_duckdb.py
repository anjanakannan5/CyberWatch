"""
Unit tests for DuckDB analytical warehouse repository.
"""

import tempfile
from pathlib import Path
from cyberwatch.storage.duckdb_repository import DuckDBRepository


def test_duckdb_schema_initialization_and_crud():
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "test.duckdb"
        repo = DuckDBRepository(db_path=db_path)
        repo.connect()

        # Check table creation
        tables_res = repo.execute_query("SHOW TABLES")
        tables = [row.get("name") or row.get("table_name") for row in tables_res]
        assert "fact_network_events" in tables
        assert "agg_window_metrics" in tables
        assert "alert_events" in tables

        # Insert sample events
        sample_events = [
            {
                "flow_id": "f-1",
                "src_ip": "192.168.1.10",
                "dst_ip": "8.8.8.8",
                "src_port": 50000,
                "dst_port": 53,
                "protocol": 17,
                "timestamp": "2026-10-23T12:00:00Z",
                "label": "BENIGN",
                "is_malicious": False,
                "total_fwd_bytes": 100,
                "total_bwd_bytes": 200,
            },
            {
                "flow_id": "f-2",
                "src_ip": "10.0.0.99",
                "dst_ip": "192.168.1.100",
                "src_port": 4000,
                "dst_port": 80,
                "protocol": 6,
                "timestamp": "2026-10-23T12:01:00Z",
                "label": "DoS Hulk",
                "is_malicious": True,
                "total_fwd_bytes": 5000,
                "total_bwd_bytes": 100,
            },
        ]
        inserted = repo.insert_events(sample_events)
        assert inserted == 2

        overview = repo.get_overview_stats()
        assert overview["total_events"] == 2
        assert overview["benign_count"] == 1
        assert overview["malicious_count"] == 1

        attack_dist = repo.get_attack_distribution()
        assert len(attack_dist) == 2

        repo.close()
