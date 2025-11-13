"""
Unit Tests for Project B Real-Time Collaboration Features
Tests all real-time functionality including presence tracking, editing status,
cursor synchronization, conflict detection, and reconnection recovery.
"""

import unittest
import asyncio
import json
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os

# Add the mocks directory to the path so we can import the mock server
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'mocks'))
from mock_server import MockRealtimeServer, UserSession, EditingSession, CursorPosition, NetworkCondition

class TestRealtimeCollaborationUnit(unittest.IsolatedAsyncioTestCase):
    """Unit tests for real-time collaboration features"""
    
    async def asyncSetUp(self):
        """Set up test environment"""
        self.config = {
            "latency_simulation": {"min_ms": 10, "max_ms": 50, "variance_percent": 10},
            "packet_loss_simulation": {"rate": 0.0, "burst_probability": 0.0},
            "disconnect_simulation": {"probability": 0.0, "duration_range_ms": [100, 200]}
        }
        self.server = MockRealtimeServer(config=self.config)
        
        # Start server
        self.server_task = asyncio.create_task(self.server.start())
        await asyncio.sleep(0.1)  # Let server initialize
    
    async def asyncTearDown(self):
        """Clean up test environment"""
        self.server.stop()
        if hasattr(self, 'server_task'):
            self.server_task.cancel()
            try:
                await self.server_task
            except asyncio.CancelledError:
                pass
    
    async def test_user_connection_basic(self):
        """Test basic user connection functionality"""
        user_data = {
            "name": "Test User",
            "avatar": "https://api.dicebear.com/7.x/avataaars/svg?seed=test",
            "color": "#3b82f6"
        }
        
        result = await self.server.simulate_user_connect("test_user", user_data)
        
        self.assertTrue(result["success"])
        self.assertIn("session_id", result)
        self.assertIn("websocket_url", result)
        
        # Verify user appears in online users
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 1)
        self.assertEqual(online_users[0]["user_id"], "test_user")
        self.assertEqual(online_users[0]["name"], "Test User")
    
    async def test_multiple_user_connections(self):
        """Test multiple users connecting simultaneously"""
        users = [
            ("kaelin", {"name": "Kaelin Martinez", "color": "#3b82f6"}),
            ("maria", {"name": "Maria Rodriguez", "color": "#ef4444"}),
            ("alex", {"name": "Alex Kim", "color": "#10b981"})
        ]
        
        # Connect all users
        results = []
        for user_id, user_data in users:
            result = await self.server.simulate_user_connect(user_id, user_data)
            results.append(result)
            await asyncio.sleep(0.1)
        
        # Verify all connections successful
        for result in results:
            self.assertTrue(result["success"])
        
        # Verify all users online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 3)
        
        online_user_ids = {user["user_id"] for user in online_users}
        expected_user_ids = {"kaelin", "maria", "alex"}
        self.assertEqual(online_user_ids, expected_user_ids)
    
    async def test_user_disconnection(self):
        """Test user disconnection and cleanup"""
        # Connect user
        result = await self.server.simulate_user_connect("test_user", {"name": "Test User"})
        session_id = result["session_id"]
        
        # Verify user is online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 1)
        
        # Disconnect user
        disconnect_result = await self.server.simulate_user_disconnect(session_id)
        
        self.assertTrue(disconnect_result["success"])
        
        # Verify user is no longer online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 0)
    
    async def test_edit_session_lifecycle(self):
        """Test complete edit session lifecycle"""
        # Connect user
        result = await self.server.simulate_user_connect("editor", {"name": "Editor User"})
        session_id = result["session_id"]
        
        # Start editing
        edit_start = await self.server.simulate_edit_start(session_id, "title", "task_detail", 10)
        self.assertTrue(edit_start["success"])
        self.assertFalse(edit_start["conflict_detected"])
        
        # Verify editing status
        editing_status = self.server.get_editing_status()
        self.assertIn("title", editing_status)
        self.assertEqual(editing_status["title"]["user_id"], "editor")
        
        # Update editing content
        edit_update = await self.server.simulate_edit_update(
            session_id, "title", "task_detail", "New Title Content", 25
        )
        self.assertTrue(edit_update["success"])
        
        # Verify updated content
        editing_status = self.server.get_editing_status()
        self.assertEqual(editing_status["title"]["content"], "New Title Content")
        
        # End editing
        edit_end = await self.server.simulate_edit_end(session_id, "title", "task_detail")
        self.assertTrue(edit_end["success"])
        
        # Verify editing session cleaned up
        editing_status = self.server.get_editing_status()
        self.assertNotIn("title", editing_status)
    
    async def test_conflict_detection(self):
        """Test conflict detection when multiple users edit same field"""
        # Connect two users
        result1 = await self.server.simulate_user_connect("user1", {"name": "User One"})
        result2 = await self.server.simulate_user_connect("user2", {"name": "User Two"})
        
        session1 = result1["session_id"]
        session2 = result2["session_id"]
        
        # User 1 starts editing
        edit1 = await self.server.simulate_edit_start(session1, "description", "task_detail", 10)
        self.assertTrue(edit1["success"])
        self.assertFalse(edit1["conflict_detected"])
        
        # User 2 starts editing same field (should detect conflict)
        edit2 = await self.server.simulate_edit_start(session2, "description", "task_detail", 15)
        self.assertTrue(edit2["success"])
        self.assertTrue(edit2["conflict_detected"])
        
        # Verify conflict in status
        editing_status = self.server.get_editing_status()
        self.assertTrue(editing_status["description"]["conflict"])
        
        # Verify conflict metrics
        conflicts = self.server.check_conflicts()
        self.assertTrue(conflicts["has_conflicts"])
        self.assertEqual(conflicts["conflict_count"], 1)
        self.assertGreater(self.server.metrics["conflicts_detected"], 0)
    
    async def test_cursor_synchronization(self):
        """Test cursor position synchronization"""
        # Connect multiple users
        users = ["user1", "user2", "user3"]
        sessions = {}
        
        for user_id in users:
            result = await self.server.simulate_user_connect(user_id, {
                "name": f"{user_id.title()}",
                "color": f"#color{user_id[-1]}"
            })
            sessions[user_id] = result["session_id"]
        
        # Move cursors for all users
        cursor_positions = [
            (sessions["user1"], 100, 5, 10),
            (sessions["user2"], 200, 8, 15),
            (sessions["user3"], 300, 12, 20)
        ]
        
        for session_id, pos, line, col in cursor_positions:
            result = await self.server.simulate_cursor_move(session_id, pos, line, col)
            self.assertTrue(result["success"])
        
        # Verify all cursors are tracked
        cursors = self.server.get_cursor_positions()
        self.assertEqual(len(cursors), 3)
        
        # Verify cursor data integrity
        cursor_by_user = {cursor["user_id"]: cursor for cursor in cursors}
        
        for i, (session_id, pos, line, col) in enumerate(cursor_positions):
            user_id = f"user{i+1}"
            cursor = cursor_by_user[user_id]
            self.assertEqual(cursor["pos"], pos)
            self.assertEqual(cursor["line"], line)
            self.assertEqual(cursor["col"], col)
    
    async def test_cursor_update_frequency(self):
        """Test high frequency cursor updates"""
        # Connect user
        result = await self.server.simulate_user_connect("frequent_user", {"name": "Frequent User"})
        session_id = result["session_id"]
        
        # Send rapid cursor updates
        positions = [(i * 10, i, i * 2) for i in range(20)]
        
        start_time = time.time()
        for pos, line, col in positions:
            await self.server.simulate_cursor_move(session_id, pos, line, col)
            await asyncio.sleep(0.01)  # 10ms interval
        end_time = time.time()
        
        # Verify final cursor position
        cursors = self.server.get_cursor_positions()
        self.assertEqual(len(cursors), 1)
        
        final_cursor = cursors[0]
        self.assertEqual(final_cursor["pos"], 190)  # Last position
        self.assertEqual(final_cursor["line"], 19)
        self.assertEqual(final_cursor["col"], 38)
        
        # Verify performance (should complete quickly)
        total_time = end_time - start_time
        self.assertLess(total_time, 1.0)  # Should complete in under 1 second
    
    async def test_reconnection_state_recovery(self):
        """Test reconnection and state recovery"""
        # Connect user and establish state
        result = await self.server.simulate_user_connect("reconnect_user", {"name": "Reconnect User"})
        session_id = result["session_id"]
        
        # Start editing session
        await self.server.simulate_edit_start(session_id, "title", "task_detail", 10)
        
        # Move cursor
        await self.server.simulate_cursor_move(session_id, 150, 7, 12)
        
        # Capture state before disconnection
        state_before = await self.server.get_full_state()
        
        # Simulate disconnection
        disconnect_result = await self.server.simulate_user_disconnect(session_id, "network_interruption")
        self.assertTrue(disconnect_result["success"])
        
        # Verify user is offline
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 0)
        
        # Simulate reconnection
        reconnect_result = await self.server.simulate_reconnection("reconnect_user", session_id)
        self.assertTrue(reconnect_result["success"])
        self.assertTrue(reconnect_result["state_recovered"])
        
        # Verify user is back online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 1)
        self.assertEqual(online_users[0]["user_id"], "reconnect_user")
        
        # Verify reconnection metrics
        self.assertGreater(self.server.metrics["reconnections"], 0)
    
    async def test_network_condition_simulation(self):
        """Test different network condition simulations"""
        # Test each network condition
        conditions = ["normal", "slow", "packet_loss", "unstable"]
        
        for condition in conditions:
            result = self.server.set_network_condition(condition)
            self.assertTrue(result["success"])
            
            # Verify condition is set
            status = self.server.get_status()
            self.assertEqual(status["network_condition"], condition)
            
            # Test latency simulation under this condition
            start_time = time.time()
            latency = self.server.network_simulator.simulate_latency()
            end_time = time.time()
            
            # Latency should be non-negative and reasonable
            self.assertGreaterEqual(latency, 0)
            self.assertLessEqual(latency, 5.0)  # Should not exceed 5 seconds
    
    async def test_session_cleanup_on_disconnect(self):
        """Test comprehensive cleanup when users disconnect"""
        # Connect user
        result = await self.server.simulate_user_connect("cleanup_user", {"name": "Cleanup User"})
        session_id = result["session_id"]
        
        # Create various session data
        await self.server.simulate_edit_start(session_id, "title", "task_detail")
        await self.server.simulate_edit_start(session_id, "description", "task_detail")
        await self.server.simulate_cursor_move(session_id, 100, 5, 10)
        
        # Verify data exists
        editing_status = self.server.get_editing_status()
        cursors = self.server.get_cursor_positions()
        
        self.assertEqual(len(editing_status), 2)
        self.assertEqual(len(cursors), 1)
        
        # Disconnect user
        await self.server.simulate_user_disconnect(session_id)
        
        # Verify all data cleaned up
        editing_status = self.server.get_editing_status()
        cursors = self.server.get_cursor_positions()
        online_users = self.server.get_online_users()
        
        self.assertEqual(len(editing_status), 0)
        self.assertEqual(len(cursors), 0)
        self.assertEqual(len(online_users), 0)
    
    async def test_heartbeat_timeout(self):
        """Test heartbeat timeout detection"""
        # Connect user
        result = await self.server.simulate_user_connect("timeout_user", {"name": "Timeout User"})
        session_id = result["session_id"]
        
        # Manually set last activity to old timestamp to simulate timeout
        session = self.server.sessions[session_id]
        session.last_activity = datetime.now() - timedelta(seconds=35)  # Older than 30s timeout
        
        # Trigger heartbeat check manually
        current_time = datetime.now()
        timeout_threshold = current_time - timedelta(seconds=30)
        
        # Find timed out sessions
        timed_out = []
        for sid, sess in self.server.sessions.items():
            if sess.last_activity < timeout_threshold:
                timed_out.append(sid)
        
        # Verify session is detected as timed out
        self.assertIn(session_id, timed_out)
        
        # Disconnect timed out session
        if timed_out:
            await self.server.simulate_user_disconnect(session_id, "timeout")
        
        # Verify user is no longer online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 0)
    
    async def test_server_metrics_tracking(self):
        """Test server metrics and performance tracking"""
        initial_metrics = self.server.metrics.copy()
        
        # Perform various operations
        result1 = await self.server.simulate_user_connect("metrics_user1", {"name": "User 1"})
        result2 = await self.server.simulate_user_connect("metrics_user2", {"name": "User 2"})
        
        session1 = result1["session_id"]
        session2 = result2["session_id"]
        
        # Generate conflicts
        await self.server.simulate_edit_start(session1, "field1", "page1")
        await self.server.simulate_edit_start(session2, "field1", "page1")  # Conflict
        
        # Generate reconnection
        await self.server.simulate_user_disconnect(session1)
        await self.server.simulate_reconnection("metrics_user1")
        
        # Check metrics were updated
        final_metrics = self.server.metrics
        
        self.assertGreater(final_metrics["connections"], initial_metrics["connections"])
        self.assertGreater(final_metrics["conflicts_detected"], initial_metrics["conflicts_detected"])
        self.assertGreater(final_metrics["reconnections"], initial_metrics["reconnections"])
    
    async def test_concurrent_operations(self):
        """Test handling of concurrent operations"""
        # Connect multiple users concurrently
        connect_tasks = []
        for i in range(5):
            task = asyncio.create_task(
                self.server.simulate_user_connect(f"concurrent_user_{i}", {"name": f"User {i}"})
            )
            connect_tasks.append(task)
        
        # Wait for all connections
        results = await asyncio.gather(*connect_tasks)
        
        # Verify all connections successful
        for result in results:
            self.assertTrue(result["success"])
        
        # Verify all users online
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 5)
        
        # Perform concurrent cursor updates
        sessions = [result["session_id"] for result in results]
        cursor_tasks = []
        
        for i, session_id in enumerate(sessions):
            task = asyncio.create_task(
                self.server.simulate_cursor_move(session_id, i * 100, i * 2, i * 3)
            )
            cursor_tasks.append(task)
        
        cursor_results = await asyncio.gather(*cursor_tasks)
        
        # Verify all cursor updates successful
        for result in cursor_results:
            self.assertTrue(result["success"])
        
        # Verify all cursors tracked
        cursors = self.server.get_cursor_positions()
        self.assertEqual(len(cursors), 5)

class TestRealtimeIntegration(unittest.IsolatedAsyncioTestCase):
    """Integration tests using test data scenarios"""
    
    async def asyncSetUp(self):
        """Set up integration test environment"""
        self.config = {
            "latency_simulation": {"min_ms": 10, "max_ms": 50, "variance_percent": 10},
            "packet_loss_simulation": {"rate": 0.0, "burst_probability": 0.0},
            "disconnect_simulation": {"probability": 0.0, "duration_range_ms": [100, 200]}
        }
        self.server = MockRealtimeServer(config=self.config)
        
        # Load test data
        test_data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'test_data.json')
        with open(test_data_path, 'r') as f:
            self.test_data = json.load(f)
        
        # Start server
        self.server_task = asyncio.create_task(self.server.start())
        await asyncio.sleep(0.1)
    
    async def asyncTearDown(self):
        """Clean up integration test environment"""
        self.server.stop()
        if hasattr(self, 'server_task'):
            self.server_task.cancel()
            try:
                await self.server_task
            except asyncio.CancelledError:
                pass
    
    async def test_presence_basic_scenario(self):
        """Test basic presence scenario from test data"""
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "presence_basic")
        
        # Execute events
        for event in test_case["events"]:
            if event["action"] == "user_connect":
                result = await self.server.simulate_user_connect(
                    event["user"], 
                    event["user_data"]
                )
                self.assertTrue(result["success"])
                
                # Small delay to simulate real timing
                await asyncio.sleep(0.1)
        
        # Verify final state matches expectations
        online_users = self.server.get_online_users()
        expected_final_state = test_case["expected_ui_states"][-1]
        
        self.assertEqual(len(online_users), expected_final_state["online_count"])
        
        # Check avatars are present
        user_ids = {user["user_id"] for user in online_users}
        expected_avatars = set(expected_final_state["avatars"])
        self.assertEqual(user_ids, expected_avatars)
    
    async def test_field_editing_scenario(self):
        """Test field editing scenario from test data"""
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "field_editing")
        
        # Set up initial state (connect users)
        for user_id in test_case["initial_state"]["online_users"]:
            await self.server.simulate_user_connect(user_id, {"name": user_id.title()})
        
        # Get session for the editing user
        editing_user = test_case["events"][0]["user"]
        session_id = None
        for sid, session in self.server.sessions.items():
            if session.user_id == editing_user:
                session_id = sid
                break
        
        self.assertIsNotNone(session_id)
        
        # Execute events
        for event in test_case["events"]:
            if event["action"] == "edit_start":
                result = await self.server.simulate_edit_start(
                    session_id,
                    event["field"],
                    test_case["initial_state"]["page"],
                    event["cursor"]["pos"]
                )
                self.assertTrue(result["success"])
                
            elif event["action"] == "edit_update":
                result = await self.server.simulate_edit_update(
                    session_id,
                    event["field"],
                    test_case["initial_state"]["page"],
                    event["content"],
                    event["cursor"]["pos"]
                )
                self.assertTrue(result["success"])
                
            elif event["action"] == "edit_end":
                result = await self.server.simulate_edit_end(
                    session_id,
                    event["field"],
                    test_case["initial_state"]["page"]
                )
                self.assertTrue(result["success"])
            
            await asyncio.sleep(0.1)
        
        # Verify editing session is cleaned up
        editing_status = self.server.get_editing_status()
        self.assertEqual(len(editing_status), 0)
    
    async def test_cursor_sync_scenario(self):
        """Test cursor synchronization scenario from test data"""
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "cursor_sync")
        
        # Connect users
        sessions = {}
        for user_id in test_case["initial_state"]["online_users"]:
            result = await self.server.simulate_user_connect(user_id, {
                "name": user_id.title(),
                "color": {"kaelin": "#3b82f6", "maria": "#ef4444", "alex": "#10b981"}[user_id]
            })
            sessions[user_id] = result["session_id"]
        
        # Execute cursor events
        for event in test_case["events"]:
            if event["action"] in ["cursor_move", "typing"]:
                session_id = sessions[event["user"]]
                result = await self.server.simulate_cursor_move(
                    session_id,
                    event["cursor"]["pos"],
                    event["cursor"]["line"],
                    event["cursor"]["col"]
                )
                self.assertTrue(result["success"])
                
                await asyncio.sleep(0.05)
        
        # Verify cursor positions
        cursors = self.server.get_cursor_positions()
        expected_final_cursors = test_case["expected_ui_states"][-1]["cursors"]
        
        self.assertEqual(len(cursors), len(expected_final_cursors))
        
        # Verify cursor data
        cursor_by_user = {cursor["user_id"]: cursor for cursor in cursors}
        for expected_cursor in expected_final_cursors:
            user_id = expected_cursor["user"]
            actual_cursor = cursor_by_user[user_id]
            
            self.assertEqual(actual_cursor["pos"], expected_cursor["pos"])
            self.assertEqual(actual_cursor["line"], expected_cursor["line"])
            self.assertEqual(actual_cursor["col"], expected_cursor["col"])
    
    async def test_concurrent_conflict_scenario(self):
        """Test concurrent conflict scenario from test data"""
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "concurrent_conflict")
        
        # Connect users
        sessions = {}
        for user_id in test_case["initial_state"]["online_users"]:
            result = await self.server.simulate_user_connect(user_id, {"name": user_id.title()})
            sessions[user_id] = result["session_id"]
        
        # Execute conflicting edit events
        for event in test_case["events"]:
            session_id = sessions[event["user"]]
            
            if event["action"] == "edit_start":
                result = await self.server.simulate_edit_start(
                    session_id,
                    event["field"],
                    test_case["initial_state"]["page"],
                    event["cursor"]["pos"]
                )
                self.assertTrue(result["success"])
                
            elif event["action"] == "edit_update":
                result = await self.server.simulate_edit_update(
                    session_id,
                    event["field"],
                    test_case["initial_state"]["page"],
                    event["content"],
                    event["cursor"]["pos"]
                )
                self.assertTrue(result["success"])
            
            await asyncio.sleep(0.05)
        
        # Verify conflict was detected
        conflicts = self.server.check_conflicts()
        self.assertTrue(conflicts["has_conflicts"])
        self.assertGreater(self.server.metrics["conflicts_detected"], 0)
        
        # Verify editing status shows conflict
        editing_status = self.server.get_editing_status()
        self.assertTrue(editing_status["description"]["conflict"])
    
    async def test_reconnection_recovery_scenario(self):
        """Test reconnection recovery scenario from test data"""
        test_case = next(tc for tc in self.test_data["test_cases"] if tc["test_id"] == "reconnection_recovery")
        
        # Set up initial state
        sessions = {}
        for user_id in test_case["initial_state"]["online_users"]:
            result = await self.server.simulate_user_connect(user_id, {"name": user_id.title()})
            sessions[user_id] = result["session_id"]
        
        # Set up editing state for maria
        maria_session = sessions["maria"]
        await self.server.simulate_edit_start(maria_session, "description", "task_detail")
        
        # Execute disconnection event
        kaelin_session = sessions["kaelin"]
        disconnect_result = await self.server.simulate_user_disconnect(kaelin_session, "network_interruption")
        self.assertTrue(disconnect_result["success"])
        
        # Verify kaelin is offline but maria's editing continues
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 1)
        self.assertEqual(online_users[0]["user_id"], "maria")
        
        editing_status = self.server.get_editing_status()
        self.assertIn("description", editing_status)
        self.assertEqual(editing_status["description"]["user_id"], "maria")
        
        # Wait then reconnect
        await asyncio.sleep(0.5)
        reconnect_result = await self.server.simulate_reconnection("kaelin", kaelin_session)
        self.assertTrue(reconnect_result["success"])
        self.assertTrue(reconnect_result["state_recovered"])
        
        # Verify both users online and state preserved
        online_users = self.server.get_online_users()
        self.assertEqual(len(online_users), 2)
        
        user_ids = {user["user_id"] for user in online_users}
        self.assertEqual(user_ids, {"kaelin", "maria"})
        
        # Verify maria's editing state is still preserved
        editing_status = self.server.get_editing_status()
        self.assertIn("description", editing_status)
        self.assertEqual(editing_status["description"]["user_id"], "maria")

if __name__ == "__main__":
    # Run all tests
    unittest.main(verbosity=2)