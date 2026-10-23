"""
Unit tests for CyberWatch Flask REST API endpoints.
"""

import pytest
from cyberwatch.api.app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True})
    return app.test_client()


def test_health_endpoint(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["success"] is True
    assert data["data"]["status"] == "healthy"


def test_overview_endpoint(client):
    r = client.get("/api/overview")
    assert r.status_code == 200
    data = r.get_json()
    assert data["success"] is True
    # Can be either populated total_events or empty_state
    assert "total_events" in data["data"] or "empty_state" in data["data"]


def test_events_endpoint(client):
    r = client.get("/api/events?page=1&per_page=5")
    assert r.status_code == 200
    data = r.get_json()
    assert data["success"] is True
    assert "events" in data["data"]


def test_services_status_endpoint(client):
    r = client.get("/api/services/status")
    assert r.status_code == 200
    data = r.get_json()
    assert data["success"] is True
    services = data["data"]
    for expected in ["api", "duckdb", "hbase", "kafka", "spark"]:
        assert expected in services


def test_attack_analytics_endpoint(client):
    r = client.get("/api/analytics/attacks")
    assert r.status_code == 200
    data = r.get_json()
    assert data["success"] is True
    assert isinstance(data["data"], list)
