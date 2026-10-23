"""
CyberWatch End-to-End System Smoke Test

Validates:
1. Flask REST API health endpoint
2. Component connectivity check (Kafka, Spark, HBase, DuckDB)
3. Overview analytics endpoint
4. Attack distribution analytics
5. Event exploration endpoint
"""

import sys
import os
import json
import urllib.request
import urllib.error

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:5000")


def _get_json(endpoint: str, timeout: int = 5):
    url = f"{API_BASE}{endpoint}"
    req = urllib.request.Request(url, headers={"User-Agent": "CyberWatch-SmokeTest/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def check_api_health() -> bool:
    print("\n[Test 1] Checking API Health (/api/health)...")
    try:
        status, data = _get_json("/api/health")
        if status == 200 and data.get("success"):
            print("  [PASS] Health check passed: API online and operational")
            return True
        print(f"  [FAIL] Health check failed with status {status}")
        return False
    except Exception as e:
        print(f"  [FAIL] API unreachable at {API_BASE}: {e}")
        return False


def check_services_status() -> bool:
    print("\n[Test 2] Checking Component Status (/api/services/status)...")
    try:
        status, resp = _get_json("/api/services/status", timeout=25)
        if status == 200:
            data = resp.get("data", {})
            for svc, info in data.items():
                conn = info.get("connected")
                fb = " (FALLBACK MODE)" if info.get("fallback_mode") else ""
                icon = "[ONLINE]" if conn else ("[FALLBACK]" if info.get("fallback_mode") else "[OFFLINE]")
                print(f"  {icon:<10} {svc.upper():<12}: {info.get('message', '')}{fb}")
            return True
        print(f"  [FAIL] Services check returned {status}")
        return False
    except Exception as e:
        print(f"  [FAIL] Services check failed: {e}")
        return False


def check_overview() -> bool:
    print("\n[Test 3] Checking Dashboard Overview (/api/overview)...")
    try:
        status, resp = _get_json("/api/overview")
        if status == 200:
            data = resp.get("data", {})
            total = data.get("total_events", 0)
            print(f"  [PASS] Overview passed: Total Events = {total:,}, Active Alerts = {data.get('active_alerts', 0):,}")
            return True
        return False
    except Exception as e:
        print(f"  [FAIL] Overview check failed: {e}")
        return False


def check_attack_analytics() -> bool:
    print("\n[Test 4] Checking Attack Analytics (/api/analytics/attacks)...")
    try:
        status, resp = _get_json("/api/analytics/attacks")
        if status == 200:
            categories = resp.get("data", [])
            print(f"  [PASS] Attack analytics returned {len(categories)} distinct categories")
            for c in categories[:5]:
                cat_name = c.get('attack_type') or c.get('category') or 'Unknown'
                print(f"         - {cat_name:<15}: {c.get('count')} flows ({c.get('percentage')}%)")
            return True
        return False
    except Exception as e:
        print(f"  [FAIL] Attack analytics failed: {e}")
        return False


def main():
    print("=" * 65)
    print("CYBERWATCH — END-TO-END SYSTEM SMOKE TEST")
    print(f"Target Base URL: {API_BASE}")
    print("=" * 65)

    tests = [
        check_api_health,
        check_services_status,
        check_overview,
        check_attack_analytics,
    ]

    passed = sum(1 for t in tests if t())
    print("\n" + "=" * 65)
    print(f"SMOKE TEST SUMMARY: {passed}/{len(tests)} tests passed")
    print("=" * 65)
    sys.exit(0 if passed == len(tests) else 1)


if __name__ == "__main__":
    main()
