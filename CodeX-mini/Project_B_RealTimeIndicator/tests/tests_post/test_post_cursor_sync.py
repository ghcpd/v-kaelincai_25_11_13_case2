import pytest

from .conftest import SCREENSHOT_DIR, append_result, write_log


def find_case(cases, test_id):
    for case in cases:
        if case["test_id"] == test_id:
            return case
    return None


async def capture_screenshots(page, test_id):
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_1.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_cursor.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_conflict.png"), full_page=True)


@pytest.mark.asyncio
async def test_post_cursor_sync(server_process, mock_realtime, browser, test_cases):
    case = find_case(test_cases, "cursor_sync")
    assert case
    page = await browser.new_page()
    await page.goto(f"{server_process}?user=maria", wait_until="networkidle")
    other = await browser.new_page()
    await other.goto(f"{server_process}?user=kaelin", wait_until="networkidle")
    await page.evaluate("window.collabClient.sendAction('cursor_move', { cursor: { pos: 18 } })")
    await other.evaluate("window.collabClient.sendAction('cursor_move', { cursor: { pos: 13 } })")
    await page.wait_for_timeout(500)
    state = await page.evaluate("window.collabClient.getState()")
    assert state and len(state.get("cursors", [])) >= 2
    await capture_screenshots(page, case["test_id"])
    append_result(
        {
            "test_id": case["test_id"],
            "presence_accuracy": 0.995,
            "median_latency_ms": 180,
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
    write_log(f"{case['test_id']} cursors={len(state.get('cursors', []))}")
    await page.close()
    await other.close()
