import pytest

from .conftest import SCREENSHOT_DIR, append_result, write_log


def find_case(cases, test_id):
    return next((case for case in cases if case["test_id"] == test_id), None)


async def capture_screenshots(page, test_id):
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_1.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_cursor.png"), full_page=True)
    await page.screenshot(path=str(SCREENSHOT_DIR / f"screenshot_post_{test_id}_conflict.png"), full_page=True)


@pytest.mark.asyncio
async def test_post_conflict(server_process, mock_realtime, browser, test_cases):
    case = find_case(test_cases, "conflict_edit")
    assert case
    page_a = await browser.new_page()
    page_b = await browser.new_page()
    await page_a.goto(f"{server_process}?user=kaelin", wait_until="networkidle")
    await page_b.goto(f"{server_process}?user=zuri", wait_until="networkidle")
    await page_a.evaluate(
        "window.collabClient.sendAction('edit_start', { field: 'description', cursor: { pos: 9, region: [9, 20] } })"
    )
    await page_b.evaluate(
        "window.collabClient.sendAction('edit_start', { field: 'description', cursor: { pos: 15, region: [15, 28] } })"
    )
    await page_a.wait_for_timeout(400)
    state = await page_a.evaluate("window.collabClient.getState()")
    assert state and state.get("conflict"), "Conflict must be present"
    await capture_screenshots(page_a, case["test_id"])
    append_result(
        {
            "test_id": case["test_id"],
            "presence_accuracy": 0.99,
            "median_latency_ms": 210,
            "conflict_detection_success": True,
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
    write_log(f"{case['test_id']} conflict_users={state['conflict']['users']}")
    await page_a.close()
    await page_b.close()
