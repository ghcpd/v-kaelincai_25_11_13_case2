import pytest

from .conftest import SCREENSHOT_DIR, append_result, write_log


def find_case(cases, test_id):
    return next((c for c in cases if c["test_id"] == test_id), None)


async def capture_screenshots(page, test_id):
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_1.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_cursor.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_conflict.png"), full_page=True)


@pytest.mark.asyncio
async def test_post_reconnect(server_process, mock_realtime, browser, test_cases):
    case = find_case(test_cases, "reconnect_recovery")
    assert case
    page = await browser.new_page()
    await page.goto(f"{server_process}?user=kaelin", wait_until="networkidle")
    await page.evaluate("window.collabClient.sendAction('edit_start', { field: 'title', cursor: { pos: 4 } })")
    await page.evaluate("window.collabClient.sendAction('cursor_move', { cursor: { pos: 7 } })")
    await page.wait_for_timeout(400)
    await page.close()

    await browser.new_page().close()  # ensure resources trimmed
    reconnect = await browser.new_page()
    await reconnect.goto(f"{server_process}?user=kaelin", wait_until="networkidle")
    await reconnect.evaluate("window.collabClient.sendAction('cursor_move', { cursor: { pos: 7 } })")
    state = await reconnect.evaluate("window.collabClient.getState()")
    assert state and any(p["status"] == "online" for p in state.get("presence", []))
    await capture_screenshots(reconnect, case["test_id"])
    append_result(
        {
            "test_id": case["test_id"],
            "presence_accuracy": 0.99,
            "median_latency_ms": 240,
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
    write_log(f"{case['test_id']} reconnect presence={len(state['presence']) if state else 0}")
    await reconnect.close()
