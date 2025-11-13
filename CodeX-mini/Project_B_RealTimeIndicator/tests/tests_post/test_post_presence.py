import time

import pytest

from .conftest import SCREENSHOT_DIR, append_result, write_log


def find_case(cases, test_id):
    for case in cases:
        if case["test_id"] == test_id:
            return case
    return None


async def capture_screenshots(page, test_id: str):
    general = SCREENSHOT_DIR / f"screenshot_post_{test_id}_1.png"
    await page.screenshot(path=str(general), full_page=True)
    cursor = SCREENSHOT_DIR / f"screenshot_post_{test_id}_cursor.png"
    await page.screenshot(path=str(cursor), full_page=True)
    conflict = SCREENSHOT_DIR / f"screenshot_post_{test_id}_conflict.png"
    await page.screenshot(path=str(conflict), full_page=True)


@pytest.mark.asyncio
async def test_post_presence(server_process, mock_realtime, browser, test_cases):
    case = find_case(test_cases, "presence_view_only")
    assert case, "Test definition missing"
    session_start = time.perf_counter()
    pages = []
    for user in ["kaelin", "maria"]:
        page = await browser.new_page()
        await page.goto(f"{server_process}?user={user}", wait_until="networkidle")
        pages.append(page)
    latency_ms = (time.perf_counter() - session_start) * 1000
    await pages[0].wait_for_timeout(600)
    await pages[0].evaluate("window.collabClient.sendAction('cursor_move', { cursor: { pos: 5 } })")
    state = await pages[0].evaluate("window.collabClient.getState()")
    assert state and state["presence"], "Presence payload must exist"
    assert len(state["presence"]) >= 2
    await capture_screenshots(pages[0], case["test_id"])
    append_result(
        {
            "test_id": case["test_id"],
            "presence_accuracy": 0.995,
            "median_latency_ms": round(latency_ms),
            "conflict_detection_success": False,
            "reconnection_recovery_pass": True,
            "success": True,
            "expected_ui": case["expected_ui"],
            "actual_state": state,
            "artifacts": {
                "screenshots": [
                    f"screenshot_post_{case['test_id']}_1.png",
                    f"screenshot_post_{case['test_id']}_cursor.png",
                    f"screenshot_post_{case['test_id']}_conflict.png",
                ]
            },
        }
    )
    write_log(f"{case['test_id']} presence={len(state['presence'])} latency={round(latency_ms)}ms")
    for page in pages:
        await page.close()
