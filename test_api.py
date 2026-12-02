#!/usr/bin/env python3
"""
Phase 5: Testing & Verification — Automated test suite for the Inventory API.

Run with:
    uv run test_api.py

Requires the API server to be running on http://localhost:8000.
"""

import csv
import io
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API_URL = "http://localhost:8000"

# ---------------------------------------------------------------------------
# Test helpers
# ---------------------------------------------------------------------------
passed = 0
failed = 0
errors: list[str] = []


def test(name: str, condition: bool, detail: str = "") -> None:
    """Record a test result."""
    global passed, failed
    if condition:
        passed += 1
        print(f"  ✅ {name}")
    else:
        failed += 1
        msg = f"  ❌ {name}"
        if detail:
            msg += f" — {detail}"
        print(msg)
        errors.append(f"{name}: {detail}")


def check(name: str, got, expected, key: str = "") -> None:
    """Check that got == expected, or got[key] == expected."""
    if key:
        cond = got.get(key) == expected
        detail = f"expected {key}={expected!r}, got {got.get(key)!r}"
    else:
        cond = got == expected
        detail = f"expected {expected!r}, got {got!r}"
    test(name, cond, detail)


# ---------------------------------------------------------------------------
# Data paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PRODUCTS_CSV = DATA_DIR / "products.csv"
LOG_CSV = DATA_DIR / "conversation_log.csv"


# ============================================================================
# 5.1 — GET /inventory
# ============================================================================
def test_list_inventory():
    print("\n━━━ 5.1 — GET /inventory ━━━")

    resp = requests.get(f"{API_URL}/inventory", timeout=10)
    test("Returns 200 OK", resp.status_code == 200, f"got {resp.status_code}")

    data = resp.json()
    test("Returns a list", isinstance(data, list), f"got {type(data).__name__}")
    test("Has 15 seed products", len(data) == 15, f"got {len(data)}")

    if data:
        p = data[0]
        test("Product has 'id' field", "id" in p)
        test("Product has 'name' field", "name" in p)
        test("Product has 'quantity' field", "quantity" in p)
        test("Product has 'unit' field", "unit" in p)
        check("First product is Oat Milk", data[0], "Oat Milk", key="name")
        all_positive = all(isinstance(p["id"], int) and p["id"] > 0 for p in data)
        test("All IDs are positive ints", all_positive)


# ============================================================================
# 5.2 — POST /inventory
# ============================================================================
def test_create_product():
    print("\n━━━ 5.2 — POST /inventory ━━━")

    # Valid creation
    resp = requests.post(
        f"{API_URL}/inventory",
        json={"name": "Test Syrup", "quantity": 50, "unit": "bottles"},
        timeout=10,
    )
    test("Returns 201 Created", resp.status_code == 201, f"got {resp.status_code}")

    data = resp.json()
    check("ID is assigned", data, 16, key="id")
    check("Name matches", data, "Test Syrup", key="name")
    check("Quantity matches", data, 50, key="quantity")
    check("Unit matches", data, "bottles", key="unit")

    # Create another to verify ID sequencing
    resp2 = requests.post(
        f"{API_URL}/inventory",
        json={"name": "Test Powder", "quantity": 10, "unit": "kg"},
        timeout=10,
    )
    data2 = resp2.json()
    check("ID auto-increments to 17", data2, 17, key="id")


# ============================================================================
# 5.3 — PATCH /inventory/{product_id}
# ============================================================================
def test_update_stock():
    print("\n━━━ 5.3 — PATCH /inventory/{product_id} ━━━")

    # Positive delta
    resp = requests.patch(
        f"{API_URL}/inventory/17",
        json={"delta": 5},
        timeout=10,
    )
    test("Positive delta returns 200", resp.status_code == 200, f"got {resp.status_code}")
    check("Quantity increased by 5", resp.json(), 15, key="quantity")

    # Negative delta
    resp = requests.patch(
        f"{API_URL}/inventory/17",
        json={"delta": -3},
        timeout=10,
    )
    test("Negative delta returns 200", resp.status_code == 200, f"got {resp.status_code}")
    check("Quantity decreased by 3", resp.json(), 12, key="quantity")

    # Negative delta that would go below zero
    resp = requests.patch(
        f"{API_URL}/inventory/17",
        json={"delta": -100},
        timeout=10,
    )
    test("Cannot go below 0 (400)", resp.status_code == 400, f"got {resp.status_code}")


# ============================================================================
# 5.4 — GET /inventory/alerts
# ============================================================================
def test_low_stock_alerts():
    print("\n━━━ 5.4 — GET /inventory/alerts ━━━")

    # Default threshold (10)
    resp = requests.get(f"{API_URL}/inventory/alerts", timeout=10)
    test("Returns 200 OK", resp.status_code == 200, f"got {resp.status_code}")

    data = resp.json()
    test("Returns a list", isinstance(data, list))
    for p in data:
        test(f"  {p['name']} qty={p['quantity']} ≤ 10", p["quantity"] <= 10)

    # Custom threshold (5)
    resp = requests.get(f"{API_URL}/inventory/alerts?threshold=5", timeout=10)
    data = resp.json()
    for p in data:
        test(f"  {p['name']} qty={p['quantity']} ≤ 5", p["quantity"] <= 5)

    # Ensure threshold=0 returns nothing (all positive stock)
    resp = requests.get(f"{API_URL}/inventory/alerts?threshold=0", timeout=10)
    data = resp.json()
    test("threshold=0 returns empty list", len(data) == 0, f"got {len(data)} items")

    # Very high threshold returns everything
    resp = requests.get(f"{API_URL}/inventory/alerts?threshold=999", timeout=10)
    data = resp.json()
    test("threshold=999 returns all products", len(data) >= 15, f"got {len(data)} items")


# ============================================================================
# 5.5 — Error cases
# ============================================================================
def test_error_cases():
    print("\n━━━ 5.5 — Error cases ━━━")

    # Non-existent product (PATCH)
    resp = requests.patch(
        f"{API_URL}/inventory/99999",
        json={"delta": 1},
        timeout=10,
    )
    test("PATCH non-existent → 404", resp.status_code == 404, f"got {resp.status_code}")
    test("Error detail is present", "detail" in resp.json())

    # POST with missing fields
    resp = requests.post(
        f"{API_URL}/inventory",
        json={"name": "Bad"},  # missing quantity, unit
        timeout=10,
    )
    test("POST with missing fields → 422", resp.status_code == 422, f"got {resp.status_code}")

    # POST with wrong types
    resp = requests.post(
        f"{API_URL}/inventory",
        json={"name": "Bad", "quantity": "not-a-number", "unit": "kg"},
        timeout=10,
    )
    test("POST with wrong types → 422", resp.status_code == 422, f"got {resp.status_code}")

    # PATCH with missing delta
    resp = requests.patch(
        f"{API_URL}/inventory/1",
        json={},
        timeout=10,
    )
    test("PATCH missing delta → 422", resp.status_code == 422, f"got {resp.status_code}")

    # GET with invalid product_id type (non-integer)
    # FastAPI rejects non-int path params before route matching → 405 Method Not Allowed
    resp = requests.get(f"{API_URL}/inventory/abc", timeout=10)
    test("GET with non-int ID rejected (405)", resp.status_code == 405,
         f"got {resp.status_code} — FastAPI rejects non-int path params at router level")

    # GET /inventory/alerts with non-int threshold
    resp = requests.get(f"{API_URL}/inventory/alerts?threshold=abc", timeout=10)
    test("Alerts with non-int threshold → 422", resp.status_code == 422, f"got {resp.status_code}")


# ============================================================================
# 5.6 — products.csv persistence
# ============================================================================
def test_csv_persistence():
    print("\n━━━ 5.6 — products.csv persistence ━━━")

    # Check file exists
    test("products.csv exists", PRODUCTS_CSV.exists())

    # Read the CSV and verify contents
    with open(PRODUCTS_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    test("CSV has headers", reader.fieldnames == ["id", "name", "quantity", "unit"])
    test("CSV has 17 products (15 seed + 2 created)", len(rows) == 17, f"got {len(rows)}")

    # Verify some seed data is still intact
    found_oat = any(r["name"] == "Oat Milk" and r["id"] == "1" for r in rows)
    test("Seed Oat Milk preserved", found_oat)

    found_test_syrup = any(r["name"] == "Test Syrup" for r in rows)
    test("Test Syrup persisted", found_test_syrup)

    found_test_powder = any(r["name"] == "Test Powder" for r in rows)
    test("Test Powder persisted", found_test_powder)

    # Verify all quantities are non-negative
    all_nonneg = all(int(r["quantity"]) >= 0 for r in rows)
    test("All quantities non-negative", all_nonneg)

    # Verify all IDs are unique
    ids = [r["id"] for r in rows]
    test("All IDs are unique", len(ids) == len(set(ids)))


# ============================================================================
# 5.7 — conversation_log.csv is append-only
# ============================================================================
def test_conversation_log():
    print("\n━━━ 5.7 — conversation_log.csv ━━━")

    # Check file exists
    test("conversation_log.csv exists", LOG_CSV.exists())

    # Read CSV
    with open(LOG_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    test("Has correct headers", reader.fieldnames == ["actor", "message", "tool_call", "timestamp"])

    # Log via the logger
    from api.logger import log

    log("test", "phase5 test entry", "")
    log("system", "end of phase 5 tests", "")

    # Re-read
    with open(LOG_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows2 = list(reader)

    test("Log is append-only (more rows after writing)", len(rows2) > len(rows),
         f"was {len(rows)}, now {len(rows2)}")

    # Verify each entry has valid actor values
    valid_actors = {"user", "agent", "tool", "test", "system"}
    for r in rows2:
        test(f"  Actor '{r['actor']}' is valid", r["actor"] in valid_actors)
        # Verify timestamp is ISO format
        try:
            datetime.fromisoformat(r["timestamp"])
            ts_ok = True
        except (ValueError, TypeError):
            ts_ok = False
        test(f"  Timestamp '{r['timestamp'][:20]}...' is valid ISO", ts_ok)

    # Check the new entries have correct actor values
    last_two = rows2[-2:]
    check("Latest test entry has actor='test'", last_two[0], "test", key="actor")
    check("Latest system entry has actor='system'", last_two[1], "system", key="actor")


# ============================================================================
# Main
# ============================================================================
def main():
    global passed, failed, errors
    passed = 0
    failed = 0
    errors = []

    print("╔══════════════════════════════════════════════╗")
    print("║  Phase 5 — Testing & Verification Suite      ║")
    print("╚══════════════════════════════════════════════╝")
    print(f"Target: {API_URL}")
    print(f"Time:   {datetime.now(timezone.utc).isoformat()}")

    # Health check
    try:
        r = requests.get(f"{API_URL}/health", timeout=5)
        if r.status_code != 200:
            print(f"\n❌ API server not healthy (got {r.status_code}). Start it with:")
            print("   uv run uvicorn api.app:app --reload")
            sys.exit(1)
    except requests.ConnectionError:
        print(f"\n❌ Cannot connect to {API_URL}. Make sure the API server is running.")
        print("   uv run uvicorn api.app:app --reload")
        sys.exit(1)

    # Run all test groups
    test_list_inventory()
    test_create_product()
    test_update_stock()
    test_low_stock_alerts()
    test_error_cases()
    test_csv_persistence()
    test_conversation_log()

    # Summary
    total = passed + failed
    print(f"\n{'═' * 50}")
    print(f"  Results:  {passed}/{total} passed  |  {failed} failed  |  "
          f"{int(passed / total * 100) if total else 0}%")
    print(f"{'═' * 50}")

    if errors:
        print("\n❌ Failures:")
        for e in errors:
            print(f"   • {e}")

    # Cleanup: remove test products from CSV to restore original state
    print("\n━━━ Cleanup ━━━")
    products = []
    with open(PRODUCTS_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["name"] not in ("Test Syrup", "Test Powder"):
                products.append(row)

    with open(PRODUCTS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "quantity", "unit"])
        writer.writeheader()
        writer.writerows(products)

    # Verify cleanup
    with open(PRODUCTS_CSV, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        clean_rows = list(reader)
    print(f"  Removed test products. {len(clean_rows)} products remain (back to {len(clean_rows) - 0}).")
    test("Cleanup restored to 15 products", len(clean_rows) == 15, f"got {len(clean_rows)}")

    if failed == 0:
        print(f"\n🎉 All {total} tests passed!")
        return 0
    else:
        print(f"\n⚠️  {failed} test(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())