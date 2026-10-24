"""
CyberWatch Flask Application Factory

Provides the HTTP REST API backend for the CyberWatch cybersecurity platform.

Usage:
  python -m cyberwatch.api.app
  # or
  flask --app src/cyberwatch/api/app run --port 5000
"""

from __future__ import annotations

import argparse
import logging
from typing import Any

from flask import Flask, jsonify
from flask_cors import CORS

from cyberwatch.api.routes import api_bp
from cyberwatch.logging_config import setup_logging

logger = logging.getLogger(__name__)


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Application factory for CyberWatch Flask backend."""
    setup_logging()

    app = Flask(__name__)

    # Default configuration
    app.config.from_mapping(
        SECRET_KEY="cyberwatch-dev-secret-key",
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    # Enable CORS for all routes (allows React dev server at :5173 to query backend)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Register blueprints
    app.register_blueprint(api_bp)

    # Root route with system info
    @app.route("/", methods=["GET"])
    def root():
        return jsonify({
            "service": "CyberWatch Real-Time Attack Detection REST API",
            "version": "0.1.0",
            "status": "online",
            "endpoints": [
                "/api/health",
                "/api/overview",
                "/api/events",
                "/api/events/<event_id>",
                "/api/alerts",
                "/api/analytics/attacks",
                "/api/analytics/protocols",
                "/api/analytics/windows",
                "/api/ml/metrics",
                "/api/services/status",
                "/api/simulation/start",
                "/api/simulation/stop",
                "/api/simulation/status",
            ],
        })

    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"success": False, "error": "Endpoint or resource not found", "status": 404}), 404

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"success": False, "error": "Bad request", "status": 400}), 400

    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({"success": False, "error": "Internal server error", "status": 500}), 500

    return app


def main():
    parser = argparse.ArgumentParser(description="CyberWatch Flask REST API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host address to bind")
    parser.add_argument("--port", type=int, default=5000, help="Port to listen on")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    args = parser.parse_args()

    app = create_app()
    print(f"\n[CyberWatch] Flask API server starting on http://{args.host}:{args.port}")

    try:
        import waitress
        print(f"[CyberWatch] Serving with production-grade Waitress WSGI server (threads=6)")
        waitress.serve(app, host=args.host, port=args.port, threads=6)
    except ImportError:
        app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)


if __name__ == "__main__":
    main()
