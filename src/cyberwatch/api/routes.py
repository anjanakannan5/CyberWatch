"""
CyberWatch Flask REST API Blueprint & Routes

Exposes endpoints for:
- Health check & service connectivity status
- Dashboard overview analytics
- Paginated event exploration & single event inspection
- Alert triage and threat intelligence
- Transport protocol and attack category analytics
- 5-minute sliding window time-series metrics
- Supervised ML model performance metrics (confusion matrix, ROC-AUC, F1)
- Replay / synthetic simulation controls
"""

from __future__ import annotations

import logging
from typing import Any

from flask import Blueprint, jsonify, request

from cyberwatch.api.services import CyberWatchService, ServiceStatus, SimulationManager
from cyberwatch.config import get_settings

logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__, url_prefix="/api")

# Service layer instances
_settings = get_settings()
_service = CyberWatchService()
_status_checker = ServiceStatus(_settings)
_sim_manager = SimulationManager()


def _json_response(data: Any, status: int = 200, error: str | None = None) -> tuple[Any, int]:
    """Standardized JSON API response structure."""
    payload = {
        "success": error is None,
        "data": data,
        "error": error,
        "version": "0.1.0",
    }
    return jsonify(payload), status


@api_bp.route("/health", methods=["GET"])
def health_check():
    """Service health check endpoint."""
    return _json_response({
        "status": "healthy",
        "service": "CyberWatch REST API",
    })


@api_bp.route("/overview", methods=["GET"])
def get_overview():
    """Aggregated dashboard overview statistics."""
    try:
        data = _service.get_overview()
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/overview: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/events", methods=["GET"])
def get_events():
    """Paginated list of network flow records."""
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 25))
        filter_type = request.args.get("filter_type")
        filter_value = request.args.get("filter_value")
        sort_by = request.args.get("sort_by", "timestamp")
        sort_order = request.args.get("sort_order", "desc")

        data = _service.get_events(
            page=page,
            per_page=per_page,
            filter_type=filter_type,
            filter_value=filter_value,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/events: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/events/<event_id>", methods=["GET"])
def get_event_detail(event_id: str):
    """Retrieve detailed forensics for a specific network event."""
    try:
        data = _service.get_event_by_id(event_id)
        if not data:
            return _json_response(None, status=404, error=f"Event '{event_id}' not found")
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/events/{event_id}: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/alerts", methods=["GET"])
def get_alerts():
    """Retrieve detected threats and anomaly alerts."""
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 25))
        severity = request.args.get("severity")
        alert_type = request.args.get("alert_type")

        data = _service.get_alerts(
            page=page,
            per_page=per_page,
            severity=severity,
            alert_type=alert_type,
        )
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/alerts: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/analytics/attacks", methods=["GET"])
def get_attack_analytics():
    """Attack category distribution and volume aggregations."""
    try:
        data = _service.get_attack_distribution()
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/analytics/attacks: {e}")
        return _json_response([], status=500, error=str(e))


@api_bp.route("/analytics/protocols", methods=["GET"])
def get_protocol_analytics():
    """Transport protocol distribution and attack breakdown."""
    try:
        data = _service.get_protocol_distribution()
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/analytics/protocols: {e}")
        return _json_response([], status=500, error=str(e))


@api_bp.route("/analytics/windows", methods=["GET"])
def get_window_analytics():
    """5-minute sliding window time-series metrics."""
    try:
        hours = int(request.args.get("hours", 24))
        data = _service.get_window_metrics(hours=hours)
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/analytics/windows: {e}")
        return _json_response([], status=500, error=str(e))


@api_bp.route("/ml/metrics", methods=["GET"])
def get_ml_metrics():
    """Supervised ML model performance metrics and comparison."""
    try:
        data = _service.get_ml_metrics()
        if data.get("empty_state"):
            return _json_response(data, status=200)
        return _json_response(data)
    except Exception as e:
        logger.error(f"Error in /api/ml/metrics: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/services/status", methods=["GET"])
def get_services_status():
    """
    Honest connectivity and health status across all architecture components.
    Accurately indicates whether HBase is running in fallback mode.
    """
    try:
        status_data = _status_checker.check_all()
        return _json_response(status_data)
    except Exception as e:
        logger.error(f"Error in /api/services/status: {e}")
        return _json_response({}, status=500, error=str(e))


@api_bp.route("/simulation/start", methods=["POST"])
def start_simulation():
    """Start local event producer in synthetic or replay mode."""
    try:
        req_data = request.get_json(silent=True) or {}
        mode = req_data.get("mode", "synthetic")
        rate = int(req_data.get("rate", 20))
        max_events = int(req_data.get("max_events", 1000))

        res = _sim_manager.start(mode=mode, rate=rate, max_events=max_events)
        return _json_response(res)
    except Exception as e:
        logger.error(f"Error starting simulation: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/simulation/stop", methods=["POST"])
def stop_simulation():
    """Stop running event producer process."""
    try:
        res = _sim_manager.stop()
        return _json_response(res)
    except Exception as e:
        logger.error(f"Error stopping simulation: {e}")
        return _json_response(None, status=500, error=str(e))


@api_bp.route("/simulation/status", methods=["GET"])
def get_simulation_status():
    """Check running status of event producer."""
    try:
        res = _sim_manager.status()
        return _json_response(res)
    except Exception as e:
        logger.error(f"Error checking simulation status: {e}")
        return _json_response(None, status=500, error=str(e))
