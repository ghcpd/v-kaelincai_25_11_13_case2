import pytest
from playwright.async_api import Page


@pytest.mark.asyncio
async def test_pre_conflict_absent(server_process, browser):
    page: Page = await browser.new_page()
    await page.goto(server_process, wait_until="networkidle")
    assert await page.query_selector("#conflict-dialog") is None
    await page.close()
