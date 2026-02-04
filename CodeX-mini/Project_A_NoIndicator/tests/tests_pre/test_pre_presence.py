import json
import time
from pathlib import Path

import pytest
from playwright.async_api import Page

from .conftest import record_result, write_log


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = PROJECT_ROOT / "screenshots"
DATA_FILE = PROJECT_ROOT / "data" / "test_data.json"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
TEST_CASES = json.loads(DATA_FILE.read_text())["tests"]


@pytest.mark.asyncio
@pytest.mark.parametrize("case", TEST_CASES, ids=lambda c: c["test_id"])
async def test_pre_baseline(server_process, browser, case: dict):
    page: Page = await browser.new_page()
    page.on("console", lambda msg: write_log(f"{case['test_id']} console: {msg.text}"))
    start = time.perf_counter()
    await page.goto(server_process, wait_until="networkidle")
    latency_ms = (time.perf_counter() - start) * 1000
    indicator_element = await page.query_selector("#collab-indicator")
    assert indicator_element is None, "Baseline should not render real-time container"
    screenshot_path = SCREENSHOT_DIR / f"screenshot_pre_{case['test_id']}_1.png"
    await page.screenshot(path=str(screenshot_path), full_page=True)
    write_log(f"{case['test_id']} latency_ms={latency_ms:.1f} indicator_missing=True")
    record_result(
        {
            "test_id": case["test_id"],
            "scenario": case["description"],
            "presence_accuracy": 0.0,
            "median_latency_ms": round(latency_ms),
            "conflict_detection_success": False,
            "reconnection_recovery_pass": False,
            "ui_snapshot": {
                "avatars": [],
                "field_status": {},
                "cursors": [],
                "conflict": False,
            },
            "artifacts": {
                "screenshot": str(screenshot_path.relative_to(PROJECT_ROOT)),
                "log_entries": f"log_pre.txt",
            },
        }
    )
    await page.close()
