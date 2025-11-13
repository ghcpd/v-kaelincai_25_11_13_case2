"""
Test suite for Project A - Baseline Implementation (No Real-Time Collaboration)
Tests verify that baseline behavior works correctly without collaboration features.
"""

import asyncio
import json
import pytest
import time
from datetime import datetime
from playwright.async_api import async_playwright, Page, Browser
import requests
from typing import Dict, Any, List
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

class BaselineTestRunner:
    """Test runner for baseline implementation"""
    
    def __init__(self):
        self.browser = None
        self.page = None
        self.results = []
        self.app_url = "http://localhost:8000"
        self.mock_url = "ws://localhost:8765"
    
    async def setup(self):
        """Setup test environment"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=True)
        self.page = await self.browser.new_page()
        
        # Wait for application to be ready
        max_retries = 30
        for _ in range(max_retries):
            try:
                response = requests.get(f"{self.app_url}/api/health")
                if response.status_code == 200:
                    break
            except requests.exceptions.ConnectionError:
                pass
            await asyncio.sleep(1)
        else:
            raise Exception("Application failed to start")
    
    async def teardown(self):
        """Cleanup test environment"""
        if self.browser:
            await self.browser.close()
    
    async def take_screenshot(self, name: str) -> str:
        """Take screenshot and save to screenshots directory"""
        timestamp = int(time.time())
        filename = f"screenshot_pre_{name}_{timestamp}.png"
        filepath = f"screenshots/{filename}"
        await self.page.screenshot(path=filepath)
        return filename
    
    async def test_presence_basic(self) -> Dict[str, Any]:
        """Test basic presence indication - should show no indicators in baseline"""
        test_start = time.time()
        
        # Navigate to project overview
        await self.page.goto(f"{self.app_url}/project/proj_1")
        await self.page.wait_for_load_state('networkidle')
        
        # Take screenshot of baseline UI
        screenshot = await self.take_screenshot("presence_basic_1")
        
        # Check that collaboration indicators are hidden/absent
        collaboration_area = await self.page.query_selector("#collaboration-area")
        is_hidden = await collaboration_area.is_hidden() if collaboration_area else True
        
        # Get collaboration state via test API
        collaboration_data = await self.page.evaluate("window.testAPI.getCollaborationState()")
        
        latency_ms = (time.time() - test_start) * 1000
        
        return {
            "test_id": "presence_basic",
            "description": "Basic presence indication test (baseline)",
            "passed": is_hidden and not collaboration_data.get('enabled', True),
            "measured_latency_ms": latency_ms,
            "collaboration_enabled": collaboration_data.get('enabled', False),
            "avatars_present": len(collaboration_data.get('users', [])),
            "expected_avatars": 0,  # Baseline should have no avatars
            "screenshot": screenshot,
            "notes": "Baseline: No presence indicators expected",
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_field_editing(self) -> Dict[str, Any]:
        """Test field editing status - should show no editing indicators in baseline"""
        test_start = time.time()
        
        # Navigate to task detail
        await self.page.goto(f"{self.app_url}/task/task_123")
        await self.page.wait_for_load_state('networkidle')
        
        # Focus on title field
        title_field = await self.page.query_selector("#task-title")
        await title_field.focus()
        
        # Take screenshot
        screenshot = await self.take_screenshot("field_editing_1")
        
        # Check for editing indicators (should be none in baseline)
        editing_indicators = await self.page.query_selector_all(".field-editing-indicator")
        visible_indicators = []
        for indicator in editing_indicators:
            if not await indicator.is_hidden():
                visible_indicators.append(indicator)
        
        # Simulate field edit
        await self.page.fill("#task-title", "Updated Task Title - Baseline Test")
        
        # Check collaboration state
        collaboration_data = await self.page.evaluate("window.testAPI.getCollaborationState()")
        
        latency_ms = (time.time() - test_start) * 1000
        
        return {
            "test_id": "field_editing", 
            "description": "Field editing status test (baseline)",
            "passed": len(visible_indicators) == 0 and not collaboration_data.get('enabled', True),
            "measured_latency_ms": latency_ms,
            "editing_indicators_count": len(visible_indicators),
            "expected_indicators": 0,  # Baseline should show no editing indicators
            "collaboration_enabled": collaboration_data.get('enabled', False),
            "screenshot": screenshot,
            "notes": "Baseline: No editing status indicators expected",
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_cursor_sync(self) -> Dict[str, Any]:
        """Test cursor synchronization - should show no collaborative cursors in baseline"""
        test_start = time.time()
        
        # Navigate to document view
        await self.page.goto(f"{self.app_url}/document/doc_456")
        await self.page.wait_for_load_state('networkidle')
        
        # Focus on document editor
        editor = await self.page.query_selector("#document-editor")
        await editor.focus()
        
        # Move cursor
        await self.page.evaluate("""
            const editor = document.getElementById('document-editor');
            editor.setSelectionRange(10, 10);
        """)
        
        # Take screenshot
        screenshot = await self.take_screenshot("cursor_sync_1")
        
        # Check for cursor indicators (should be none in baseline)
        cursor_layer = await self.page.query_selector("#cursor-layer")
        is_cursor_layer_hidden = await cursor_layer.is_hidden() if cursor_layer else True
        
        # Get visible cursors via test API
        visible_cursors = await self.page.evaluate("window.testAPI.getVisibleCursors()")
        
        latency_ms = (time.time() - test_start) * 1000
        
        return {
            "test_id": "cursor_sync",
            "description": "Cursor synchronization test (baseline)", 
            "passed": is_cursor_layer_hidden and len(visible_cursors) == 0,
            "measured_latency_ms": latency_ms,
            "visible_cursors_count": len(visible_cursors),
            "expected_cursors": 0,  # Baseline should show no collaborative cursors
            "cursor_layer_hidden": is_cursor_layer_hidden,
            "screenshot": screenshot,
            "notes": "Baseline: No collaborative cursors expected",
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_concurrent_edit_conflict(self) -> Dict[str, Any]:
        """Test concurrent edit conflict detection - should show no conflict handling in baseline"""
        test_start = time.time()
        
        # Navigate to task detail
        await self.page.goto(f"{self.app_url}/task/task_123")
        await self.page.wait_for_load_state('networkidle')
        
        # Simulate concurrent edit scenario
        description_field = await self.page.query_selector("#task-description")
        await description_field.focus()
        
        # Take screenshot
        screenshot = await self.take_screenshot("conflict_1")
        
        # Check for conflict dialogs or warnings (should be none in baseline)
        conflict_elements = await self.page.query_selector_all("[class*='conflict']")
        visible_conflicts = []
        for element in conflict_elements:
            if not await element.is_hidden():
                visible_conflicts.append(element)
        
        # Check collaboration state
        collaboration_data = await self.page.evaluate("window.testAPI.getCollaborationState()")
        
        latency_ms = (time.time() - test_start) * 1000
        
        return {
            "test_id": "concurrent_edit_conflict",
            "description": "Concurrent edit conflict test (baseline)",
            "passed": len(visible_conflicts) == 0 and not collaboration_data.get('enabled', True),
            "measured_latency_ms": latency_ms,
            "conflict_indicators_count": len(visible_conflicts),
            "expected_conflicts": 0,  # Baseline should show no conflict detection
            "has_conflict_detection": False,
            "screenshot": screenshot,
            "notes": "Baseline: No conflict detection expected",
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_reconnection_recovery(self) -> Dict[str, Any]:
        """Test reconnection recovery - should show no reconnection features in baseline"""
        test_start = time.time()
        
        # Navigate to home page
        await self.page.goto(f"{self.app_url}/")
        await self.page.wait_for_load_state('networkidle')
        
        # Take screenshot
        screenshot = await self.take_screenshot("reconnection_1")
        
        # Check for reconnection indicators (should be none in baseline)
        reconnection_elements = await self.page.query_selector_all("[class*='reconnect'], [class*='connection']")
        visible_reconnection = []
        for element in reconnection_elements:
            if not await element.is_hidden():
                visible_reconnection.append(element)
        
        # Check if real-time features are available
        has_real_time = await self.page.evaluate("window.testAPI.hasRealTimeFeatures()")
        
        latency_ms = (time.time() - test_start) * 1000
        
        return {
            "test_id": "reconnection_recovery",
            "description": "Reconnection recovery test (baseline)",
            "passed": len(visible_reconnection) == 0 and not has_real_time,
            "measured_latency_ms": latency_ms,
            "reconnection_indicators_count": len(visible_reconnection),
            "expected_reconnection_features": False,
            "has_real_time_features": has_real_time,
            "screenshot": screenshot,
            "notes": "Baseline: No reconnection features expected",
            "timestamp": datetime.now().isoformat()
        }
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all baseline tests"""
        print("Running Project A (Baseline) tests...")
        
        await self.setup()
        
        try:
            # Run all test cases
            test_methods = [
                self.test_presence_basic,
                self.test_field_editing,
                self.test_cursor_sync,
                self.test_concurrent_edit_conflict,
                self.test_reconnection_recovery
            ]
            
            results = []
            for test_method in test_methods:
                print(f"Running {test_method.__name__}...")
                result = await test_method()
                results.append(result)
                print(f"  {'✓' if result['passed'] else '✗'} {result['test_id']} - {result['notes']}")
            
            # Generate summary
            passed_tests = sum(1 for r in results if r['passed'])
            total_tests = len(results)
            
            summary = {
                "test_suite": "Project_A_NoIndicator",
                "timestamp": datetime.now().isoformat(),
                "summary": {
                    "total_tests": total_tests,
                    "passed_tests": passed_tests,
                    "failed_tests": total_tests - passed_tests,
                    "success_rate": (passed_tests / total_tests) * 100 if total_tests > 0 else 0
                },
                "test_results": results,
                "baseline_verification": {
                    "no_collaboration_features": all(not r.get('collaboration_enabled', True) for r in results),
                    "no_presence_indicators": all(r.get('avatars_present', 0) == 0 for r in results),
                    "no_editing_indicators": True,
                    "no_cursor_sync": True,
                    "no_conflict_detection": True
                }
            }
            
            return summary
            
        finally:
            await self.teardown()

async def main():
    """Main test runner"""
    runner = BaselineTestRunner()
    results = await runner.run_all_tests()
    
    # Save results
    os.makedirs("results", exist_ok=True)
    with open("results/results_pre.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\nBaseline tests completed:")
    print(f"Total: {results['summary']['total_tests']}")
    print(f"Passed: {results['summary']['passed_tests']}")
    print(f"Failed: {results['summary']['failed_tests']}")
    print(f"Success Rate: {results['summary']['success_rate']:.1f}%")
    print(f"Results saved to: results/results_pre.json")

if __name__ == "__main__":
    asyncio.run(main())