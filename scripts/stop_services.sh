#!/bin/bash
# CyberWatch Linux/macOS Service Shutdown Script

echo "Stopping CyberWatch services..."
pkill -f "cyberwatch.api.app"
pkill -f "vite"
echo "All CyberWatch processes terminated."
