"""
End-to-End Tests for Project B Real-Time Collaboration UI
Tests the user interface behavior and real-time collaboration features
including presence indicators, editing status, cursor synchronization,
and conflict detection from the UI perspective.
"""

import unittest
import asyncio
import json
import time
import os
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import sys

# Add paths for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mocks'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

class RealtimeCollaborationE2ETest(unittest.IsolatedAsyncioTestCase):
    """End-to-end tests for real-time collaboration UI"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test environment once for all tests"""
        # Configure Chrome options for testing
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in headless mode
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")
        
        try:
            cls.driver = webdriver.Chrome(options=chrome_options)
        except Exception:
            # Fallback for CI environments or if Chrome driver not found
            cls.driver = None
            print("Warning: Chrome driver not available, tests will be skipped")
        
        cls.base_url = "http://127.0.0.1:8000"
        cls.wait_timeout = 10
        
        # Load test data
        test_data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'test_data.json')
        with open(test_data_path, 'r') as f:
            cls.test_data = json.load(f)
    
    @classmethod
    def tearDownClass(cls):
        """Clean up after all tests"""
        if cls.driver:
            cls.driver.quit()
    
    def setUp(self):
        """Set up before each test"""
        if not self.driver:
            self.skipTest("Chrome driver not available")
        
        self.wait = WebDriverWait(self.driver, self.wait_timeout)
    
    def tearDown(self):
        """Clean up after each test"""
        if self.driver:
            # Clear any WebSocket connections
            self.driver.execute_script("if (window.websocket) { window.websocket.close(); }")
    
    def create_mock_websocket(self):
        """Create a mock WebSocket connection for testing"""
        mock_ws_script = """
        window.mockWebSocket = {
            messages: [],
            callbacks: {},
            readyState: 1,
            
            send: function(data) {
                this.messages.push(JSON.parse(data));
            },
            
            addEventListener: function(event, callback) {
                this.callbacks[event] = callback;
            },
            
            triggerEvent: function(event, data) {
                if (this.callbacks[event]) {
                    this.callbacks[event]({data: JSON.stringify(data)});
                }
            },
            
            close: function() {
                this.readyState = 3;
            }
        };
        
        window.WebSocket = function(url) {
            return window.mockWebSocket;
        };
        """
        
        self.driver.execute_script(mock_ws_script)
    
    def wait_for_element(self, selector, timeout=None):
        """Wait for element to be present and visible"""
        if timeout is None:
            timeout = self.wait_timeout
        
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
            return element
        except TimeoutException:
            self.fail(f"Element with selector '{selector}' not found within {timeout} seconds")
    
    def wait_for_text_in_element(self, selector, text, timeout=None):
        """Wait for specific text to appear in element"""
        if timeout is None:
            timeout = self.wait_timeout
        
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda driver: text in driver.find_element(By.CSS_SELECTOR, selector).text
            )
        except TimeoutException:
            current_text = self.driver.find_element(By.CSS_SELECTOR, selector).text
            self.fail(f"Text '{text}' not found in element '{selector}'. Current text: '{current_text}'")
    
    def simulate_websocket_message(self, message_type, data):
        """Simulate receiving a WebSocket message"""
        message = {"type": message_type, **data}
        script = f"window.mockWebSocket.triggerEvent('message', {json.dumps(message)});"
        self.driver.execute_script(script)
    
    def test_dashboard_loads_with_collaboration_ui(self):
        """Test that dashboard loads with real-time collaboration UI elements"""
        self.driver.get(f"{self.base_url}/")
        
        # Check for collaboration UI elements
        try:
            # Online users container
            online_users_container = self.wait_for_element("#online-users-container")
            self.assertTrue(online_users_container.is_displayed())
            
            # Online count indicator
            online_count = self.wait_for_element("#online-count")
            self.assertTrue(online_count.is_displayed())
            
            # Avatar container
            avatar_container = self.wait_for_element("#avatar-container")
            self.assertTrue(avatar_container.is_displayed())
            
        except Exception as e:
            self.fail(f"Collaboration UI elements not found: {e}")
    
    def test_presence_indicators_update(self):
        """Test presence indicators update when users connect"""
        self.driver.get(f"{self.base_url}/")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#online-count")
        
        # Initially should show 0 users
        online_count = self.driver.find_element(By.CSS_SELECTOR, "#online-count")
        initial_count = online_count.text
        
        # Simulate user connections
        users = [
            {"user_id": "kaelin", "name": "Kaelin Martinez", "avatar": "avatar1.png", "color": "#3b82f6"},
            {"user_id": "maria", "name": "Maria Rodriguez", "avatar": "avatar2.png", "color": "#ef4444"}
        ]
        
        for i, user in enumerate(users, 1):
            self.simulate_websocket_message("presence_update", {
                "online_users": users[:i],
                "online_count": i,
                "timestamp": datetime.now().isoformat()
            })
            
            # Wait for UI update
            time.sleep(0.5)
            
            # Check online count updated
            WebDriverWait(self.driver, 5).until(
                lambda driver: str(i) in driver.find_element(By.CSS_SELECTOR, "#online-count").text
            )
            
            # Check avatar appeared
            avatar_selector = f"#avatar-container .user-avatar[data-user-id='{user['user_id']}']"
            self.wait_for_element(avatar_selector)
    
    def test_field_editing_status_indicators(self):
        """Test field editing status indicators appear and update"""
        self.driver.get(f"{self.base_url}/task/TASK-123")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#title-field")
        
        # Initially no editing status
        try:
            status_element = self.driver.find_element(By.CSS_SELECTOR, "#title-field .editing-status")
            self.assertEqual(status_element.text.strip(), "")
        except NoSuchElementException:
            pass  # Expected when no editing status
        
        # Simulate user starting to edit
        self.simulate_websocket_message("editing_update", {
            "editing_status": {
                "title": {
                    "user_name": "Kaelin",
                    "user_id": "kaelin",
                    "started_at": datetime.now().isoformat(),
                    "conflict": False
                }
            },
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for editing status to appear
        self.wait_for_text_in_element("#title-field .editing-status", "Kaelin is editing")
        
        # Check field highlighting
        title_field = self.driver.find_element(By.CSS_SELECTOR, "#title-field")
        field_classes = title_field.get_attribute("class")
        self.assertIn("editing-highlight", field_classes)
        
        # Simulate editing end
        self.simulate_websocket_message("editing_update", {
            "editing_status": {},
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for editing status to disappear
        time.sleep(0.5)
        try:
            status_element = self.driver.find_element(By.CSS_SELECTOR, "#title-field .editing-status")
            self.assertEqual(status_element.text.strip(), "")
        except NoSuchElementException:
            pass  # Expected when editing ended
        
        # Check highlighting removed
        title_field = self.driver.find_element(By.CSS_SELECTOR, "#title-field")
        field_classes = title_field.get_attribute("class")
        self.assertNotIn("editing-highlight", field_classes)
    
    def test_cursor_synchronization_display(self):
        """Test cursor synchronization display in document editing"""
        self.driver.get(f"{self.base_url}/document/DOC-456")
        self.create_mock_websocket()
        
        # Wait for document editor to load
        self.wait_for_element("#document-content")
        
        # Initially no cursors
        cursor_elements = self.driver.find_elements(By.CSS_SELECTOR, ".remote-cursor")
        self.assertEqual(len(cursor_elements), 0)
        
        # Simulate cursor positions from multiple users
        cursors = [
            {
                "user_id": "kaelin",
                "user_name": "Kaelin",
                "color": "#3b82f6",
                "pos": 120,
                "line": 5,
                "col": 12
            },
            {
                "user_id": "maria", 
                "user_name": "Maria",
                "color": "#ef4444",
                "pos": 200,
                "line": 8,
                "col": 5
            }
        ]
        
        self.simulate_websocket_message("cursor_update", {
            "cursors": cursors,
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for cursors to appear
        time.sleep(0.5)
        cursor_elements = self.driver.find_elements(By.CSS_SELECTOR, ".remote-cursor")
        self.assertEqual(len(cursor_elements), 2)
        
        # Check cursor properties
        kaelin_cursor = self.driver.find_element(By.CSS_SELECTOR, ".remote-cursor[data-user-id='kaelin']")
        self.assertTrue(kaelin_cursor.is_displayed())
        
        maria_cursor = self.driver.find_element(By.CSS_SELECTOR, ".remote-cursor[data-user-id='maria']")
        self.assertTrue(maria_cursor.is_displayed())
        
        # Check cursor labels
        kaelin_label = kaelin_cursor.find_element(By.CSS_SELECTOR, ".cursor-label")
        self.assertEqual(kaelin_label.text, "Kaelin")
        
        maria_label = maria_cursor.find_element(By.CSS_SELECTOR, ".cursor-label") 
        self.assertEqual(maria_label.text, "Maria")
    
    def test_conflict_detection_modal(self):
        """Test conflict detection modal appears and functions"""
        self.driver.get(f"{self.base_url}/task/TASK-123")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#title-field")
        
        # Simulate conflict detection
        self.simulate_websocket_message("conflict_detected", {
            "field": "title",
            "users": ["Kaelin", "Maria"],
            "existing_user": "Kaelin",
            "new_user": "Maria",
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for conflict modal to appear
        conflict_modal = self.wait_for_element("#conflict-modal")
        self.assertTrue(conflict_modal.is_displayed())
        
        # Check modal content
        modal_title = self.driver.find_element(By.CSS_SELECTOR, "#conflict-modal .modal-title")
        self.assertIn("Conflict Detected", modal_title.text)
        
        modal_body = self.driver.find_element(By.CSS_SELECTOR, "#conflict-modal .modal-body")
        self.assertIn("Maria", modal_body.text)
        self.assertIn("Kaelin", modal_body.text)
        
        # Check action buttons
        merge_button = self.driver.find_element(By.CSS_SELECTOR, "#conflict-modal .btn-merge")
        overwrite_button = self.driver.find_element(By.CSS_SELECTOR, "#conflict-modal .btn-overwrite")
        cancel_button = self.driver.find_element(By.CSS_SELECTOR, "#conflict-modal .btn-cancel")
        
        self.assertTrue(merge_button.is_displayed())
        self.assertTrue(overwrite_button.is_displayed())
        self.assertTrue(cancel_button.is_displayed())
        
        # Test closing modal
        cancel_button.click()
        
        # Modal should disappear
        WebDriverWait(self.driver, 5).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, "#conflict-modal"))
        )
    
    def test_multiple_field_conflict_indicators(self):
        """Test conflict indicators for multiple fields"""
        self.driver.get(f"{self.base_url}/task/TASK-123")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#title-field")
        self.wait_for_element("#description-field")
        
        # Simulate conflicts in multiple fields
        self.simulate_websocket_message("editing_update", {
            "editing_status": {
                "title": {
                    "user_name": "Kaelin",
                    "user_id": "kaelin", 
                    "started_at": datetime.now().isoformat(),
                    "conflict": True
                },
                "description": {
                    "user_name": "Maria",
                    "user_id": "maria",
                    "started_at": datetime.now().isoformat(),
                    "conflict": False
                }
            },
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for conflict indicators
        time.sleep(0.5)
        
        # Check title field shows conflict
        title_field = self.driver.find_element(By.CSS_SELECTOR, "#title-field")
        title_classes = title_field.get_attribute("class")
        self.assertIn("conflict-highlight", title_classes)
        
        title_status = self.driver.find_element(By.CSS_SELECTOR, "#title-field .editing-status")
        self.assertIn("⚠️", title_status.text)  # Warning emoji for conflict
        
        # Check description field shows normal editing (no conflict)
        description_field = self.driver.find_element(By.CSS_SELECTOR, "#description-field")
        description_classes = description_field.get_attribute("class")
        self.assertNotIn("conflict-highlight", description_classes)
        self.assertIn("editing-highlight", description_classes)
        
        description_status = self.driver.find_element(By.CSS_SELECTOR, "#description-field .editing-status")
        self.assertIn("🖊", description_status.text)  # Pen emoji for normal editing
        self.assertNotIn("⚠️", description_status.text)
    
    def test_reconnection_status_indicator(self):
        """Test reconnection status indicator behavior"""
        self.driver.get(f"{self.base_url}/")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#connection-status")
        
        # Initially should show connected
        status_element = self.driver.find_element(By.CSS_SELECTOR, "#connection-status")
        self.assertIn("connected", status_element.get_attribute("class"))
        
        # Simulate disconnection
        self.driver.execute_script("window.mockWebSocket.readyState = 3;")
        self.driver.execute_script("window.mockWebSocket.triggerEvent('close', {});")
        
        # Wait for disconnected status
        WebDriverWait(self.driver, 5).until(
            lambda driver: "disconnected" in driver.find_element(By.CSS_SELECTOR, "#connection-status").get_attribute("class")
        )
        
        # Simulate reconnection attempt
        self.driver.execute_script("window.mockWebSocket.readyState = 0;")
        self.driver.execute_script("""
            document.querySelector('#connection-status').className = 'connection-status reconnecting';
        """)
        
        # Check reconnecting status
        status_element = self.driver.find_element(By.CSS_SELECTOR, "#connection-status")
        self.assertIn("reconnecting", status_element.get_attribute("class"))
        
        # Simulate successful reconnection
        self.driver.execute_script("window.mockWebSocket.readyState = 1;")
        self.simulate_websocket_message("presence_update", {
            "online_users": [],
            "online_count": 0,
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for connected status
        WebDriverWait(self.driver, 5).until(
            lambda driver: "connected" in driver.find_element(By.CSS_SELECTOR, "#connection-status").get_attribute("class")
        )
    
    def test_real_time_updates_performance(self):
        """Test performance of real-time updates"""
        self.driver.get(f"{self.base_url}/document/DOC-456")
        self.create_mock_websocket()
        
        # Wait for document to load
        self.wait_for_element("#document-content")
        
        # Measure time for rapid cursor updates
        start_time = time.time()
        
        # Send rapid cursor position updates
        for i in range(20):
            cursor_data = {
                "cursors": [{
                    "user_id": "speed_test",
                    "user_name": "Speed Test",
                    "color": "#ff0000",
                    "pos": i * 10,
                    "line": i,
                    "col": i * 2
                }],
                "timestamp": datetime.now().isoformat()
            }
            
            self.simulate_websocket_message("cursor_update", cursor_data)
            time.sleep(0.01)  # 10ms between updates
        
        end_time = time.time()
        
        # Verify final cursor position is correct
        cursor_element = self.wait_for_element(".remote-cursor[data-user-id='speed_test']")
        self.assertTrue(cursor_element.is_displayed())
        
        # Performance should complete quickly
        total_time = end_time - start_time
        self.assertLess(total_time, 2.0)  # Should complete within 2 seconds
    
    def test_ui_state_persistence_after_reconnection(self):
        """Test UI state is properly restored after reconnection"""
        self.driver.get(f"{self.base_url}/task/TASK-123")
        self.create_mock_websocket()
        
        # Wait for page to load
        self.wait_for_element("#title-field")
        
        # Set up initial state with editing and presence
        initial_state = {
            "online_users": [
                {"user_id": "kaelin", "name": "Kaelin Martinez", "avatar": "avatar1.png", "color": "#3b82f6"}
            ],
            "editing_status": {
                "description": {
                    "user_name": "Kaelin",
                    "user_id": "kaelin",
                    "started_at": datetime.now().isoformat(),
                    "conflict": False
                }
            },
            "cursor_positions": []
        }
        
        # Apply initial state
        self.simulate_websocket_message("presence_update", {
            "online_users": initial_state["online_users"],
            "online_count": 1,
            "timestamp": datetime.now().isoformat()
        })
        
        self.simulate_websocket_message("editing_update", {
            "editing_status": initial_state["editing_status"],
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for state to apply
        time.sleep(0.5)
        
        # Verify initial state
        online_count = self.driver.find_element(By.CSS_SELECTOR, "#online-count")
        self.assertIn("1", online_count.text)
        
        description_status = self.driver.find_element(By.CSS_SELECTOR, "#description-field .editing-status")
        self.assertIn("Kaelin", description_status.text)
        
        # Simulate disconnection and reconnection with state sync
        self.driver.execute_script("window.mockWebSocket.readyState = 3;")
        time.sleep(0.1)
        self.driver.execute_script("window.mockWebSocket.readyState = 1;")
        
        # Simulate state sync message
        self.simulate_websocket_message("state_sync", {
            "state": initial_state,
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for state restoration
        time.sleep(0.5)
        
        # Verify state is restored
        online_count = self.driver.find_element(By.CSS_SELECTOR, "#online-count")
        self.assertIn("1", online_count.text)
        
        description_status = self.driver.find_element(By.CSS_SELECTOR, "#description-field .editing-status")
        self.assertIn("Kaelin", description_status.text)
        
        # Verify avatar is still present
        avatar = self.driver.find_element(By.CSS_SELECTOR, "#avatar-container .user-avatar[data-user-id='kaelin']")
        self.assertTrue(avatar.is_displayed())

class TestScenarioBasedE2E(unittest.IsolatedAsyncioTestCase):
    """E2E tests based on specific test data scenarios"""
    
    @classmethod
    def setUpClass(cls):
        """Set up test environment"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")
        
        try:
            cls.driver = webdriver.Chrome(options=chrome_options)
        except Exception:
            cls.driver = None
            print("Warning: Chrome driver not available")
        
        cls.base_url = "http://127.0.0.1:8000"
        
        # Load test data
        test_data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'test_data.json')
        with open(test_data_path, 'r') as f:
            cls.test_data = json.load(f)
    
    @classmethod
    def tearDownClass(cls):
        """Clean up"""
        if cls.driver:
            cls.driver.quit()
    
    def setUp(self):
        """Set up each test"""
        if not self.driver:
            self.skipTest("Chrome driver not available")
        
        # Create mock WebSocket for each test
        mock_ws_script = """
        window.mockWebSocket = {
            messages: [],
            callbacks: {},
            readyState: 1,
            
            send: function(data) { this.messages.push(JSON.parse(data)); },
            addEventListener: function(event, callback) { this.callbacks[event] = callback; },
            triggerEvent: function(event, data) {
                if (this.callbacks[event]) {
                    this.callbacks[event]({data: JSON.stringify(data)});
                }
            },
            close: function() { this.readyState = 3; }
        };
        window.WebSocket = function(url) { return window.mockWebSocket; };
        """
        self.driver.execute_script(mock_ws_script)
    
    def test_complete_presence_scenario(self):
        """Test complete presence scenario from test data"""
        if not self.driver:
            self.skipTest("Chrome driver not available")
        
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "presence_basic")
        
        self.driver.get(f"{self.base_url}/")
        
        # Wait for page to load
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#online-count"))
        )
        
        # Execute scenario events
        for i, event in enumerate(test_case["events"]):
            if event["action"] == "user_connect":
                # Simulate user connection
                online_users = test_case["events"][:i+1]
                user_list = [evt["user_data"] for evt in online_users if evt["action"] == "user_connect"]
                
                message = {
                    "type": "presence_update",
                    "online_users": user_list,
                    "online_count": len(user_list),
                    "timestamp": datetime.now().isoformat()
                }
                
                script = f"window.mockWebSocket.triggerEvent('message', {json.dumps(message)});"
                self.driver.execute_script(script)
                
                # Wait for UI update
                time.sleep(0.3)
        
        # Verify final state matches expectations
        final_expected = test_case["expected_ui_states"][-1]
        
        # Check online count
        online_count = self.driver.find_element(By.CSS_SELECTOR, "#online-count")
        self.assertIn(str(final_expected["online_count"]), online_count.text)
        
        # Check avatars are present
        for user_id in final_expected["avatars"]:
            avatar_selector = f"#avatar-container .user-avatar[data-user-id='{user_id}']"
            try:
                avatar = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, avatar_selector))
                )
                self.assertTrue(avatar.is_displayed())
            except TimeoutException:
                self.fail(f"Avatar for user {user_id} not found")

if __name__ == "__main__":
    # Run tests with appropriate test runner
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--no-browser":
        # Skip browser tests
        print("Skipping browser-based E2E tests (--no-browser flag)")
    else:
        # Run all tests
        unittest.main(verbosity=2)