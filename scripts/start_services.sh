#!/bin/bash
# CyberWatch Linux/macOS Service Startup Script

echo "========================================"
echo "  CyberWatch Services Startup (Linux)   "
echo "========================================"

export PYTHONPATH="src"

echo "Starting Flask API on http://localhost:5000..."
python -m cyberwatch.api.app --port 5000 > logs/api.log 2>&1 &
API_PID=$!
echo "Flask API running with PID: $API_PID"

echo "Starting React Frontend on http://localhost:5173..."
cd frontend && npm run dev > ../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..
echo "Frontend running with PID: $FRONTEND_PID"

echo "CyberWatch services are running in the background."
echo "Stop with: ./scripts/stop_services.sh"
