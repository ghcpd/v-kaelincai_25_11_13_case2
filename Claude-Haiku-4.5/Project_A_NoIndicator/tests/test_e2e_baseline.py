"""
End-to-End tests for Project A (No Collaboration Indicator)
Tests verify the user experience shows no real-time collaboration features
"""

import pytest
import asyncio
import json
import os
import time
from datetime import datetime
from playwright.async_api import async_playwright, Page, Browser, BrowserContext

# Test configuration
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), '..', 'screenshots')
TEST_TIMEOUT = 30000  # 30 seconds


class TestProjectAE2E:
    """End-to-end tests verifying Project A baseline behavior"""
    
    @pytest.fixture(scope="session")
    def event_loop(self):
        """Create event loop for async tests"""
        loop = asyncio.new_event_loop()
        yield loop
        loop.close()
    
    @pytest.fixture
    async def browser_context(self):
        """Create browser context for testing"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 720}
            )
            yield context
            await context.close()
            await browser.close()
    
    @pytest.fixture
    async def page(self, browser_context):
        """Create page for testing"""
        page = await browser_context.new_page()
        yield page
        await page.close()
    
    def ensure_screenshot_dir(self):
        """Ensure screenshot directory exists"""
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    
    async def take_screenshot(self, page: Page, name: str):
        """Take and save screenshot"""
        self.ensure_screenshot_dir()
        screenshot_path = os.path.join(SCREENSHOT_DIR, f"screenshot_pre_{name}.png")
        await page.screenshot(path=screenshot_path, full_page=True)
        return screenshot_path
    
    @pytest.mark.asyncio
    async def test_dashboard_no_presence_indicators(self, page: Page):
        """Test that dashboard shows no presence indicators"""
        await page.goto(f"{BASE_URL}/")
        
        # Wait for page to load
        await page.wait_for_selector('.projects-grid')
        
        # Take screenshot of baseline
        await self.take_screenshot(page, "presence_basic_1")
        
        # Check that collaboration elements are not visible
        avatar_container = await page.query_selector('[data-testid="avatar-container"]')
        if avatar_container:
            is_visible = await avatar_container.is_visible()
            assert not is_visible, "Avatar container should not be visible in Project A"
        
        online_count = await page.query_selector('[data-testid="online-count"]')
        if online_count:
            is_visible = await online_count.is_visible()
            assert not is_visible, "Online count should not be visible in Project A"
        
        # Check that no avatars are present
        avatars = await page.query_selector_all('.user-avatar')
        assert len(avatars) == 0, "No user avatars should be present in Project A"
    
    @pytest.mark.asyncio
    async def test_task_detail_no_field_editing_status(self, page: Page):
        """Test that task detail page shows no field editing status"""
        await page.goto(f"{BASE_URL}/task/TASK-123")
        
        # Wait for page to load
        await page.wait_for_selector('#task-form')
        
        # Take screenshot of baseline
        await self.take_screenshot(page, "field_editing_1")
        
        # Click on title field to simulate editing
        title_field = await page.query_selector('[data-testid="field-title"]')
        assert title_field is not None
        await title_field.click()
        await title_field.fill("Modified title")
        
        # Wait a moment for any potential status updates
        await page.wait_for_timeout(1000)
        
        # Take screenshot after edit attempt
        await self.take_screenshot(page, "field_editing_2")
        
        # Check that no field status is shown
        field_status = await page.query_selector('[data-testid="field-status-title"]')
        if field_status:
            is_visible = await field_status.is_visible()
            assert not is_visible, "Field status should not be visible in Project A"
        
        # Check that field is not highlighted for editing
        field_classes = await title_field.get_attribute("class")
        assert "editing" not in field_classes, "Field should not have editing class in Project A"
    
    @pytest.mark.asyncio
    async def test_document_edit_no_cursor_sync(self, page: Page):
        """Test that document editing shows no cursor synchronization"""
        await page.goto(f"{BASE_URL}/document/DOC-456")
        
        # Wait for editor to load
        await page.wait_for_selector('[data-testid="document-editor"]')
        
        # Take screenshot of baseline
        await self.take_screenshot(page, "cursor_sync_1")
        
        # Click in editor and move cursor
        editor = await page.query_selector('[data-testid="document-editor"]')
        assert editor is not None
        await editor.click()
        await editor.type("Adding some text")
        
        # Wait for potential cursor updates
        await page.wait_for_timeout(1000)
        
        # Take screenshot after cursor movement
        await self.take_screenshot(page, "cursor_sync_2")
        
        # Check that no cursor overlay is visible
        cursor_overlay = await page.query_selector('[data-testid="cursor-overlay"]')
        if cursor_overlay:
            is_visible = await cursor_overlay.is_visible()
            assert not is_visible, "Cursor overlay should not be visible in Project A"
        
        # Check that no collaborative cursors are present
        cursors = await page.query_selector_all('.collaborative-cursor')
        assert len(cursors) == 0, "No collaborative cursors should be present in Project A"
    
    @pytest.mark.asyncio
    async def test_concurrent_editing_no_conflict_detection(self, page: Page):
        """Test that concurrent editing shows no conflict detection"""
        await page.goto(f"{BASE_URL}/task/TASK-123")
        
        # Wait for page to load
        await page.wait_for_selector('#task-form')
        
        # Simulate multiple field edits
        description_field = await page.query_selector('[data-testid="field-description"]')
        assert description_field is not None
        await description_field.click()
        await description_field.fill("First user edit")
        
        # Wait for potential conflict detection
        await page.wait_for_timeout(1000)
        
        # Take screenshot of baseline state
        await self.take_screenshot(page, "concurrent_conflict_1")
        
        # Check that no conflict modal appears
        conflict_modal = await page.query_selector('[data-testid="conflict-modal"]')
        if conflict_modal:
            is_visible = await conflict_modal.is_visible()
            assert not is_visible, "Conflict modal should not be visible in Project A"
        
        # Check that no conflict warnings are shown
        conflict_warnings = await page.query_selector_all('.conflict-warning')
        assert len(conflict_warnings) == 0, "No conflict warnings should be present in Project A"
    
    @pytest.mark.asyncio
    async def test_page_refresh_no_state_recovery(self, page: Page):
        """Test that page refresh shows no state recovery features"""
        await page.goto(f"{BASE_URL}/task/TASK-123")
        
        # Wait for page to load
        await page.wait_for_selector('#task-form')
        
        # Take screenshot before refresh
        await self.take_screenshot(page, "reconnection_recovery_1")
        
        # Refresh the page
        await page.reload()
        
        # Wait for page to load again
        await page.wait_for_selector('#task-form')
        
        # Wait for any potential state recovery
        await page.wait_for_timeout(2000)
        
        # Take screenshot after refresh
        await self.take_screenshot(page, "reconnection_recovery_2")
        
        # Check that no recovery indicators are shown
        recovery_indicators = await page.query_selector_all('.recovery-indicator')
        assert len(recovery_indicators) == 0, "No recovery indicators should be present in Project A"
        
        # Check that no "reconnecting" messages appear
        reconnect_messages = await page.query_selector_all('.reconnecting-message')
        assert len(reconnect_messages) == 0, "No reconnecting messages should be present in Project A"
    
    @pytest.mark.asyncio
    async def test_multiple_tabs_no_cross_tab_sync(self, browser_context: BrowserContext):
        """Test that multiple tabs show no cross-tab synchronization"""
        # Create two pages (simulating two browser tabs)
        page1 = await browser_context.new_page()
        page2 = await browser_context.new_page()
        
        try:
            # Navigate both to the same task
            await page1.goto(f"{BASE_URL}/task/TASK-123")
            await page2.goto(f"{BASE_URL}/task/TASK-123")
            
            # Wait for both to load
            await page1.wait_for_selector('#task-form')
            await page2.wait_for_selector('#task-form')
            
            # Take screenshot of initial state
            await page1.screenshot(
                path=os.path.join(SCREENSHOT_DIR, "screenshot_pre_multi_tab_1.png"),
                full_page=True
            )
            
            # Edit in page1
            title_field1 = await page1.query_selector('[data-testid="field-title"]')
            await title_field1.click()
            await title_field1.fill("Edit from tab 1")
            
            # Wait for potential sync
            await asyncio.sleep(2)
            
            # Take screenshot of both pages
            await page1.screenshot(
                path=os.path.join(SCREENSHOT_DIR, "screenshot_pre_multi_tab_page1.png"),
                full_page=True
            )
            await page2.screenshot(
                path=os.path.join(SCREENSHOT_DIR, "screenshot_pre_multi_tab_page2.png"),
                full_page=True
            )
            
            # Check that page2 does NOT show the edit from page1
            title_field2 = await page2.query_selector('[data-testid="field-title"]')
            title_value2 = await title_field2.get_attribute("value")
            
            # In Project A, the second tab should NOT have the changes from tab 1
            assert "Edit from tab 1" not in title_value2, "Project A should not sync between tabs"
            
        finally:
            await page1.close()
            await page2.close()


class TestProjectAUIElements:
    """Test specific UI elements are properly hidden in Project A"""
    
    @pytest.mark.asyncio
    async def test_collaboration_css_classes(self, page: Page):
        """Test that collaboration CSS classes are applied to hide elements"""
        await page.goto(f"{BASE_URL}/")
        await page.wait_for_selector('.projects-grid')
        
        # Check computed styles for collaboration elements
        elements_to_check = [
            '[data-testid="avatar-container"]',
            '[data-testid="online-count"]',
            '.field-status',
            '.cursor-overlay'
        ]
        
        for selector in elements_to_check:
            element = await page.query_selector(selector)
            if element:
                display = await page.evaluate(
                    '(element) => window.getComputedStyle(element).display', 
                    element
                )
                assert display == 'none', f"Element {selector} should have display: none"
    
    @pytest.mark.asyncio
    async def test_health_endpoint_reports_no_features(self, page: Page):
        """Test that health endpoint reports no real-time features"""
        response = await page.goto(f"{BASE_URL}/api/health")
        
        if response.status == 200:
            content = await response.text()
            health_data = json.loads(content)
            
            assert health_data["status"] == "healthy"
            assert health_data["has_realtime_features"] is False


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])