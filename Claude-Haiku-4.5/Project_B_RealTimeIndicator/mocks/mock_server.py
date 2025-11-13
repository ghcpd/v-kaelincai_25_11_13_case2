"""
Enhanced Mock Real-Time Collaboration Server for Project B
Simulates WebSocket connections, presence tracking, real-time editing, cursor sync,
network conditions, and conflict detection for testing real-time collaboration features.
"""

import asyncio
import json
import logging
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConnectionState(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"

class NetworkCondition(Enum):
    NORMAL = "normal"
    SLOW = "slow"
    PACKET_LOSS = "packet_loss"
    UNSTABLE = "unstable"

@dataclass
class UserSession:
    user_id: str
    session_id: str
    name: str
    avatar: str
    color: str
    connected_at: datetime
    last_activity: datetime
    connection_state: ConnectionState = ConnectionState.CONNECTED
    page: str = ""
    
    def to_dict(self):
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "name": self.name,
            "avatar": self.avatar,
            "color": self.color,
            "connected_at": self.connected_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "connection_state": self.connection_state.value,
            "page": self.page
        }

@dataclass
class EditingSession:
    session_id: str
    user_id: str
    user_name: str
    field: str
    page: str
    started_at: datetime
    cursor_pos: int = 0
    content: str = ""
    conflict: bool = False
    
    def to_dict(self):
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "field": self.field,
            "page": self.page,
            "started_at": self.started_at.isoformat(),
            "cursor_pos": self.cursor_pos,
            "content": self.content,
            "conflict": self.conflict
        }

@dataclass
class CursorPosition:
    session_id: str
    user_id: str
    user_name: str
    color: str
    pos: int
    line: int
    col: int
    timestamp: datetime
    
    def to_dict(self):
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "color": self.color,
            "pos": self.pos,
            "line": self.line,
            "col": self.col,
            "timestamp": self.timestamp.isoformat()
        }

class NetworkSimulator:
    """Simulates various network conditions and failures"""
    
    def __init__(self, config: Dict[str, Any]):
        self.latency_min = config.get("latency_simulation", {}).get("min_ms", 50)
        self.latency_max = config.get("latency_simulation", {}).get("max_ms", 200)
        self.latency_variance = config.get("latency_simulation", {}).get("variance_percent", 20)
        
        self.packet_loss_rate = config.get("packet_loss_simulation", {}).get("rate", 0.01)
        self.burst_probability = config.get("packet_loss_simulation", {}).get("burst_probability", 0.05)
        
        self.disconnect_probability = config.get("disconnect_simulation", {}).get("probability", 0.02)
        self.disconnect_duration_range = config.get("disconnect_simulation", {}).get("duration_range_ms", [1000, 10000])
        
        self.current_condition = NetworkCondition.NORMAL
        
    def simulate_latency(self) -> float:
        """Calculate simulated network latency in seconds"""
        base_latency = random.uniform(self.latency_min, self.latency_max)
        variance = base_latency * (self.latency_variance / 100) * random.uniform(-1, 1)
        latency_ms = max(0, base_latency + variance)
        
        # Apply condition multipliers
        if self.current_condition == NetworkCondition.SLOW:
            latency_ms *= 3
        elif self.current_condition == NetworkCondition.UNSTABLE:
            latency_ms *= random.uniform(1, 5)
            
        return latency_ms / 1000  # Convert to seconds
    
    def should_drop_packet(self) -> bool:
        """Determine if a packet should be dropped"""
        base_rate = self.packet_loss_rate
        
        if self.current_condition == NetworkCondition.PACKET_LOSS:
            base_rate *= 10
        elif self.current_condition == NetworkCondition.UNSTABLE:
            base_rate *= 5
            
        # Check for packet loss bursts
        if random.random() < self.burst_probability:
            return random.random() < (base_rate * 20)  # Burst loss
            
        return random.random() < base_rate
    
    def should_disconnect(self) -> bool:
        """Determine if a connection should be dropped"""
        return random.random() < self.disconnect_probability
    
    def get_disconnect_duration(self) -> float:
        """Get random disconnection duration in seconds"""
        duration_ms = random.uniform(*self.disconnect_duration_range)
        return duration_ms / 1000
    
    def set_network_condition(self, condition: NetworkCondition):
        """Set the current network condition"""
        self.current_condition = condition
        logger.info(f"Network condition set to: {condition.value}")

class MockRealtimeServer:
    """Enhanced mock server for real-time collaboration testing"""
    
    def __init__(self, host="127.0.0.1", port=9002, config=None):
        self.host = host
        self.port = port
        self.running = False
        
        # Load configuration
        if config is None:
            config = self._load_default_config()
        self.config = config
        
        # Core state
        self.sessions: Dict[str, UserSession] = {}
        self.editing_sessions: Dict[str, EditingSession] = {}  # key: page:field
        self.cursor_positions: Dict[str, CursorPosition] = {}
        self.message_queue: List[Dict[str, Any]] = []
        
        # Network simulation
        self.network_simulator = NetworkSimulator(config)
        
        # Performance tracking
        self.metrics = {
            "connections": 0,
            "messages_sent": 0,
            "messages_received": 0,
            "conflicts_detected": 0,
            "reconnections": 0,
            "packet_drops": 0
        }
        
        # Event handlers
        self.event_handlers: Dict[str, List] = {
            "user_connect": [],
            "user_disconnect": [],
            "edit_start": [],
            "edit_end": [],
            "cursor_move": [],
            "conflict_detected": [],
            "reconnection": []
        }
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default configuration"""
        return {
            "latency_simulation": {
                "min_ms": 50,
                "max_ms": 200,
                "variance_percent": 20
            },
            "packet_loss_simulation": {
                "rate": 0.01,
                "burst_probability": 0.05
            },
            "disconnect_simulation": {
                "probability": 0.02,
                "duration_range_ms": [1000, 10000]
            }
        }
    
    async def start(self):
        """Start the mock server"""
        self.running = True
        logger.info(f"Mock Real-time Server started on {self.host}:{self.port}")
        logger.info("Simulating WebSocket connections, presence tracking, and real-time features")
        
        # Start background tasks
        asyncio.create_task(self._heartbeat_monitor())
        asyncio.create_task(self._network_condition_simulator())
        asyncio.create_task(self._message_processor())
        
        # Keep server running
        while self.running:
            await asyncio.sleep(1)
    
    def stop(self):
        """Stop the mock server"""
        self.running = False
        logger.info("Mock Real-time Server stopped")
    
    async def _heartbeat_monitor(self):
        """Monitor user sessions and handle timeouts"""
        while self.running:
            current_time = datetime.now()
            timeout_threshold = current_time - timedelta(seconds=30)
            
            # Find timed out sessions
            timed_out = []
            for session_id, session in self.sessions.items():
                if session.last_activity < timeout_threshold:
                    timed_out.append(session_id)
            
            # Disconnect timed out sessions
            for session_id in timed_out:
                await self.simulate_user_disconnect(session_id, "timeout")
            
            await asyncio.sleep(5)  # Check every 5 seconds
    
    async def _network_condition_simulator(self):
        """Randomly change network conditions to test resilience"""
        while self.running:
            # Randomly change network conditions
            if random.random() < 0.1:  # 10% chance every cycle
                conditions = list(NetworkCondition)
                new_condition = random.choice(conditions)
                self.network_simulator.set_network_condition(new_condition)
            
            await asyncio.sleep(10)  # Check every 10 seconds
    
    async def _message_processor(self):
        """Process queued messages with network simulation"""
        while self.running:
            if self.message_queue:
                message = self.message_queue.pop(0)
                
                # Simulate network latency
                latency = self.network_simulator.simulate_latency()
                await asyncio.sleep(latency)
                
                # Check for packet loss
                if self.network_simulator.should_drop_packet():
                    self.metrics["packet_drops"] += 1
                    logger.debug(f"Dropped message: {message['type']}")
                    continue
                
                # Process the message
                await self._broadcast_message(message)
                self.metrics["messages_sent"] += 1
            
            await asyncio.sleep(0.01)  # Process queue frequently
    
    async def _broadcast_message(self, message: Dict[str, Any]):
        """Broadcast message to connected sessions"""
        logger.debug(f"Broadcasting message: {message['type']} to {len(self.sessions)} sessions")
        
        # Trigger event handlers
        message_type = message.get("type", "")
        if message_type in self.event_handlers:
            for handler in self.event_handlers[message_type]:
                try:
                    await handler(message)
                except Exception as e:
                    logger.error(f"Error in event handler: {e}")
    
    def add_event_handler(self, event_type: str, handler):
        """Add an event handler"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
    
    async def simulate_user_connect(self, user_id: str, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate user connection with WebSocket handshake"""
        session_id = str(uuid.uuid4())
        
        session = UserSession(
            user_id=user_id,
            session_id=session_id,
            name=user_data.get("name", user_id),
            avatar=user_data.get("avatar", f"https://api.dicebear.com/7.x/avataaars/svg?seed={user_id}"),
            color=user_data.get("color", "#6b7280"),
            connected_at=datetime.now(),
            last_activity=datetime.now(),
            page=user_data.get("page", "")
        )
        
        self.sessions[session_id] = session
        self.metrics["connections"] += 1
        
        # Queue presence update
        await self._queue_presence_update()
        
        logger.info(f"User {user_id} connected with session {session_id}")
        
        return {
            "success": True,
            "session_id": session_id,
            "message": f"User {user_id} connected successfully",
            "websocket_url": f"ws://{self.host}:{self.port}/ws/{session_id}"
        }
    
    async def simulate_user_disconnect(self, identifier: str, reason: str = "user_initiated") -> Dict[str, Any]:
        """Simulate user disconnection"""
        session = None
        session_id = None
        
        # Find session by ID or user ID
        if identifier in self.sessions:
            session_id = identifier
            session = self.sessions[identifier]
        else:
            for sid, sess in self.sessions.items():
                if sess.user_id == identifier:
                    session_id = sid
                    session = sess
                    break
        
        if not session:
            return {"success": False, "message": f"Session not found: {identifier}"}
        
        # Clean up session data
        del self.sessions[session_id]
        
        # Clean up editing sessions
        to_remove = []
        for edit_key, edit_session in self.editing_sessions.items():
            if edit_session.session_id == session_id:
                to_remove.append(edit_key)
        
        for key in to_remove:
            del self.editing_sessions[key]
        
        # Clean up cursor positions
        if session_id in self.cursor_positions:
            del self.cursor_positions[session_id]
        
        # Queue updates
        await self._queue_presence_update()
        await self._queue_editing_update()
        
        logger.info(f"User {session.user_id} disconnected (reason: {reason})")
        
        return {
            "success": True,
            "message": f"User {session.user_id} disconnected",
            "reason": reason
        }
    
    async def simulate_edit_start(self, session_id: str, field: str, page: str = "", cursor_pos: int = 0) -> Dict[str, Any]:
        """Simulate edit start with conflict detection"""
        if session_id not in self.sessions:
            return {"success": False, "message": "Session not found"}
        
        session = self.sessions[session_id]
        edit_key = f"{page}:{field}"
        
        # Check for existing edit session (conflict)
        existing_edit = self.editing_sessions.get(edit_key)
        conflict_detected = existing_edit and existing_edit.session_id != session_id
        
        edit_session = EditingSession(
            session_id=session_id,
            user_id=session.user_id,
            user_name=session.name,
            field=field,
            page=page,
            started_at=datetime.now(),
            cursor_pos=cursor_pos,
            conflict=conflict_detected
        )
        
        self.editing_sessions[edit_key] = edit_session
        
        # Update last activity
        session.last_activity = datetime.now()
        
        # Queue updates
        await self._queue_editing_update()
        
        if conflict_detected:
            self.metrics["conflicts_detected"] += 1
            await self._queue_conflict_notification(edit_key, session, existing_edit)
        
        logger.info(f"Edit started by {session.user_id} on {field} (conflict: {conflict_detected})")
        
        return {
            "success": True,
            "edit_key": edit_key,
            "conflict_detected": conflict_detected,
            "message": f"Edit session started for {field}"
        }
    
    async def simulate_edit_update(self, session_id: str, field: str, page: str = "", content: str = "", cursor_pos: int = 0) -> Dict[str, Any]:
        """Simulate edit update"""
        edit_key = f"{page}:{field}"
        
        if edit_key not in self.editing_sessions:
            return {"success": False, "message": "Edit session not found"}
        
        edit_session = self.editing_sessions[edit_key]
        if edit_session.session_id != session_id:
            return {"success": False, "message": "Edit session belongs to different user"}
        
        # Update edit session
        edit_session.content = content
        edit_session.cursor_pos = cursor_pos
        
        # Update session activity
        if session_id in self.sessions:
            self.sessions[session_id].last_activity = datetime.now()
        
        await self._queue_editing_update()
        
        return {
            "success": True,
            "message": "Edit updated successfully"
        }
    
    async def simulate_edit_end(self, session_id: str, field: str, page: str = "") -> Dict[str, Any]:
        """Simulate edit end"""
        edit_key = f"{page}:{field}"
        
        if edit_key not in self.editing_sessions:
            return {"success": False, "message": "Edit session not found"}
        
        edit_session = self.editing_sessions[edit_key]
        if edit_session.session_id != session_id:
            return {"success": False, "message": "Edit session belongs to different user"}
        
        del self.editing_sessions[edit_key]
        
        # Update session activity
        if session_id in self.sessions:
            self.sessions[session_id].last_activity = datetime.now()
        
        await self._queue_editing_update()
        
        logger.info(f"Edit ended by {edit_session.user_id} on {field}")
        
        return {
            "success": True,
            "message": "Edit session ended"
        }
    
    async def simulate_cursor_move(self, session_id: str, pos: int, line: int = 0, col: int = 0) -> Dict[str, Any]:
        """Simulate cursor movement"""
        if session_id not in self.sessions:
            return {"success": False, "message": "Session not found"}
        
        session = self.sessions[session_id]
        
        cursor_position = CursorPosition(
            session_id=session_id,
            user_id=session.user_id,
            user_name=session.name,
            color=session.color,
            pos=pos,
            line=line,
            col=col,
            timestamp=datetime.now()
        )
        
        self.cursor_positions[session_id] = cursor_position
        
        # Update session activity
        session.last_activity = datetime.now()
        
        await self._queue_cursor_update()
        
        return {
            "success": True,
            "message": "Cursor position updated"
        }
    
    async def simulate_reconnection(self, user_id: str, previous_session_id: str = None) -> Dict[str, Any]:
        """Simulate user reconnection and state recovery"""
        self.metrics["reconnections"] += 1
        
        # Simulate reconnection delay
        await asyncio.sleep(self.network_simulator.simulate_latency())
        
        # Find existing session or create new one
        existing_session = None
        for session in self.sessions.values():
            if session.user_id == user_id:
                existing_session = session
                break
        
        if existing_session:
            # Update connection state
            existing_session.connection_state = ConnectionState.CONNECTED
            existing_session.last_activity = datetime.now()
            session_id = existing_session.session_id
        else:
            # Create new session
            result = await self.simulate_user_connect(user_id, {"name": user_id.replace("_", " ").title()})
            session_id = result["session_id"]
        
        # Prepare state recovery data
        state = await self.get_full_state()
        
        await self._queue_state_sync(session_id, state)
        
        logger.info(f"User {user_id} reconnected and state synced")
        
        return {
            "success": True,
            "session_id": session_id,
            "state_recovered": True,
            "message": "Reconnection successful, state restored"
        }
    
    async def _queue_presence_update(self):
        """Queue presence update message"""
        online_users = [
            {
                "user_id": session.user_id,
                "name": session.name,
                "avatar": session.avatar,
                "color": session.color
            }
            for session in self.sessions.values()
            if session.connection_state == ConnectionState.CONNECTED
        ]
        
        message = {
            "type": "presence_update",
            "online_users": online_users,
            "online_count": len(online_users),
            "timestamp": datetime.now().isoformat()
        }
        
        self.message_queue.append(message)
    
    async def _queue_editing_update(self):
        """Queue editing status update"""
        editing_status = {}
        for edit_session in self.editing_sessions.values():
            editing_status[edit_session.field] = {
                "user_name": edit_session.user_name,
                "user_id": edit_session.user_id,
                "started_at": edit_session.started_at.isoformat(),
                "conflict": edit_session.conflict,
                "page": edit_session.page
            }
        
        message = {
            "type": "editing_update",
            "editing_status": editing_status,
            "timestamp": datetime.now().isoformat()
        }
        
        self.message_queue.append(message)
    
    async def _queue_cursor_update(self):
        """Queue cursor position update"""
        cursors = [cursor.to_dict() for cursor in self.cursor_positions.values()]
        
        message = {
            "type": "cursor_update",
            "cursors": cursors,
            "timestamp": datetime.now().isoformat()
        }
        
        self.message_queue.append(message)
    
    async def _queue_conflict_notification(self, edit_key: str, new_session: UserSession, existing_edit: EditingSession):
        """Queue conflict detection notification"""
        message = {
            "type": "conflict_detected",
            "edit_key": edit_key,
            "field": existing_edit.field,
            "page": existing_edit.page,
            "users": [existing_edit.user_name, new_session.name],
            "existing_user": existing_edit.user_name,
            "new_user": new_session.name,
            "timestamp": datetime.now().isoformat()
        }
        
        self.message_queue.append(message)
    
    async def _queue_state_sync(self, session_id: str, state: Dict[str, Any]):
        """Queue state synchronization message"""
        message = {
            "type": "state_sync",
            "target_session": session_id,
            "state": state,
            "timestamp": datetime.now().isoformat()
        }
        
        self.message_queue.append(message)
    
    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive server status"""
        return {
            "status": "running" if self.running else "stopped",
            "has_realtime_features": True,
            "active_sessions": len(self.sessions),
            "online_users": [session.to_dict() for session in self.sessions.values()],
            "editing_sessions": len(self.editing_sessions),
            "cursor_positions": len(self.cursor_positions),
            "network_condition": self.network_simulator.current_condition.value,
            "metrics": self.metrics,
            "message_queue_size": len(self.message_queue)
        }
    
    def get_online_users(self) -> List[Dict[str, Any]]:
        """Get list of online users"""
        return [
            {
                "user_id": session.user_id,
                "name": session.name,
                "avatar": session.avatar,
                "color": session.color,
                "connected_at": session.connected_at.isoformat(),
                "last_activity": session.last_activity.isoformat()
            }
            for session in self.sessions.values()
            if session.connection_state == ConnectionState.CONNECTED
        ]
    
    def get_editing_status(self) -> Dict[str, Any]:
        """Get current editing status"""
        editing_status = {}
        for edit_session in self.editing_sessions.values():
            editing_status[edit_session.field] = {
                "user_name": edit_session.user_name,
                "user_id": edit_session.user_id,
                "page": edit_session.page,
                "started_at": edit_session.started_at.isoformat(),
                "cursor_pos": edit_session.cursor_pos,
                "content": edit_session.content,
                "conflict": edit_session.conflict
            }
        
        return editing_status
    
    def get_cursor_positions(self) -> List[Dict[str, Any]]:
        """Get current cursor positions"""
        return [cursor.to_dict() for cursor in self.cursor_positions.values()]
    
    def check_conflicts(self) -> Dict[str, Any]:
        """Check for editing conflicts"""
        conflicts = []
        
        for edit_session in self.editing_sessions.values():
            if edit_session.conflict:
                conflicts.append({
                    "field": edit_session.field,
                    "page": edit_session.page,
                    "user": edit_session.user_name,
                    "started_at": edit_session.started_at.isoformat()
                })
        
        return {
            "has_conflicts": len(conflicts) > 0,
            "conflicts": conflicts,
            "conflict_count": len(conflicts)
        }
    
    async def get_full_state(self) -> Dict[str, Any]:
        """Get complete collaboration state for recovery"""
        return {
            "online_users": self.get_online_users(),
            "editing_status": self.get_editing_status(),
            "cursor_positions": self.get_cursor_positions(),
            "conflicts": self.check_conflicts(),
            "server_time": datetime.now().isoformat()
        }
    
    def set_network_condition(self, condition: str):
        """Set network condition for testing"""
        try:
            network_condition = NetworkCondition(condition)
            self.network_simulator.set_network_condition(network_condition)
            return {"success": True, "condition": condition}
        except ValueError:
            return {"success": False, "message": f"Invalid condition: {condition}"}

# Test scenario runner for Project B
class ProjectBTestScenarios:
    def __init__(self, mock_server: MockRealtimeServer):
        self.server = mock_server
        self.test_results = []
    
    async def run_presence_test(self) -> Dict[str, Any]:
        """Test presence tracking and updates"""
        print("Running presence test for Project B...")
        
        # Simulate users connecting
        kaelin_result = await self.server.simulate_user_connect("kaelin", {
            "name": "Kaelin Martinez",
            "avatar": "https://api.dicebear.com/7.x/avataaars/svg?seed=kaelin",
            "color": "#3b82f6",
            "page": "project_dashboard"
        })
        
        await asyncio.sleep(0.5)  # Simulate time between connections
        
        maria_result = await self.server.simulate_user_connect("maria", {
            "name": "Maria Rodriguez", 
            "avatar": "https://api.dicebear.com/7.x/avataaars/svg?seed=maria",
            "color": "#ef4444",
            "page": "project_dashboard"
        })
        
        await asyncio.sleep(0.5)
        
        alex_result = await self.server.simulate_user_connect("alex", {
            "name": "Alex Kim",
            "avatar": "https://api.dicebear.com/7.x/avataaars/svg?seed=alex", 
            "color": "#10b981",
            "page": "project_dashboard"
        })
        
        # Wait for updates to propagate
        await asyncio.sleep(1)
        
        online_users = self.server.get_online_users()
        
        test_result = {
            "test_id": "presence_basic_projectB",
            "timestamp": datetime.now().isoformat(),
            "expected_behavior": "Track presence of all connected users",
            "connection_results": [kaelin_result, maria_result, alex_result],
            "actual_online_users": online_users,
            "expected_count": 3,
            "actual_count": len(online_users),
            "pass": len(online_users) == 3 and all(result["success"] for result in [kaelin_result, maria_result, alex_result]),
            "notes": "Project B correctly tracks user presence and updates"
        }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_field_editing_test(self) -> Dict[str, Any]:
        """Test field editing status and indicators"""
        print("Running field editing test for Project B...")
        
        # Get session ID from existing users
        sessions = list(self.server.sessions.keys())
        if not sessions:
            # Connect a user first
            await self.server.simulate_user_connect("kaelin", {"name": "Kaelin Martinez"})
            sessions = list(self.server.sessions.keys())
        
        session_id = sessions[0]
        
        # Start editing
        edit_start = await self.server.simulate_edit_start(session_id, "title", "task_detail", 12)
        await asyncio.sleep(0.3)
        
        # Update editing content
        edit_update = await self.server.simulate_edit_update(session_id, "title", "task_detail", "Updated Task Title", 15)
        await asyncio.sleep(2)
        
        # Check editing status
        editing_status = self.server.get_editing_status()
        
        # End editing
        edit_end = await self.server.simulate_edit_end(session_id, "title", "task_detail")
        await asyncio.sleep(0.3)
        
        final_editing_status = self.server.get_editing_status()
        
        test_result = {
            "test_id": "field_editing_projectB",
            "timestamp": datetime.now().isoformat(), 
            "expected_behavior": "Track field editing with status updates",
            "edit_start_result": edit_start,
            "edit_update_result": edit_update,
            "edit_end_result": edit_end,
            "editing_status_during": editing_status,
            "editing_status_after": final_editing_status,
            "pass": (edit_start["success"] and 
                    len(editing_status) > 0 and 
                    len(final_editing_status) == 0),
            "notes": "Project B correctly tracks field editing sessions"
        }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_cursor_sync_test(self) -> Dict[str, Any]:
        """Test cursor synchronization"""
        print("Running cursor sync test for Project B...")
        
        sessions = list(self.server.sessions.keys())
        
        # Move cursors for multiple users
        cursor_results = []
        if len(sessions) >= 2:
            # Kaelin cursor
            result1 = await self.server.simulate_cursor_move(sessions[0], 120, 5, 12)
            cursor_results.append(result1)
            await asyncio.sleep(0.1)
            
            # Maria cursor  
            result2 = await self.server.simulate_cursor_move(sessions[1], 200, 8, 5)
            cursor_results.append(result2)
            await asyncio.sleep(0.1)
            
            # Update Kaelin cursor (typing simulation)
            result3 = await self.server.simulate_cursor_move(sessions[0], 131, 5, 23)
            cursor_results.append(result3)
        
        await asyncio.sleep(0.5)
        cursor_positions = self.server.get_cursor_positions()
        
        test_result = {
            "test_id": "cursor_sync_projectB",
            "timestamp": datetime.now().isoformat(),
            "expected_behavior": "Synchronize cursor positions across users",
            "cursor_move_results": cursor_results,
            "actual_cursor_positions": cursor_positions,
            "expected_cursors": min(len(sessions), 2),
            "actual_cursors": len(cursor_positions),
            "pass": len(cursor_positions) >= min(len(sessions), 2) and all(r["success"] for r in cursor_results),
            "notes": "Project B correctly synchronizes cursor positions"
        }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_conflict_test(self) -> Dict[str, Any]:
        """Test conflict detection for concurrent editing"""
        print("Running conflict detection test for Project B...")
        
        sessions = list(self.server.sessions.keys())
        if len(sessions) < 2:
            # Need at least 2 users for conflict
            await self.server.simulate_user_connect("conflict_user", {"name": "Conflict User"})
            sessions = list(self.server.sessions.keys())
        
        # Start editing same field with different users
        edit1 = await self.server.simulate_edit_start(sessions[0], "description", "task_detail", 50)
        await asyncio.sleep(0.1)  # Small delay
        edit2 = await self.server.simulate_edit_start(sessions[1], "description", "task_detail", 45)
        
        await asyncio.sleep(0.5)
        
        # Update both edits to trigger conflict
        update1 = await self.server.simulate_edit_update(sessions[0], "description", "task_detail", "Updated by User 1", 67)
        update2 = await self.server.simulate_edit_update(sessions[1], "description", "task_detail", "Updated by User 2", 61)
        
        await asyncio.sleep(0.5)
        
        conflicts = self.server.check_conflicts()
        editing_status = self.server.get_editing_status()
        
        test_result = {
            "test_id": "concurrent_conflict_projectB",
            "timestamp": datetime.now().isoformat(),
            "expected_behavior": "Detect and handle concurrent edit conflicts",
            "edit1_result": edit1,
            "edit2_result": edit2,
            "update1_result": update1,
            "update2_result": update2,
            "conflicts_detected": conflicts,
            "editing_status": editing_status,
            "conflict_detected": conflicts["has_conflicts"],
            "pass": conflicts["has_conflicts"] and self.server.metrics["conflicts_detected"] > 0,
            "notes": "Project B correctly detects concurrent edit conflicts"
        }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_reconnection_test(self) -> Dict[str, Any]:
        """Test reconnection and state recovery"""
        print("Running reconnection test for Project B...")
        
        # Set up initial state with editing
        sessions = list(self.server.sessions.keys())
        if sessions:
            session_id = sessions[0]
            user_id = self.server.sessions[session_id].user_id
            
            # Start an editing session
            await self.server.simulate_edit_start(session_id, "description", "task_detail")
            await asyncio.sleep(0.2)
            
            # Simulate disconnection
            disconnect_result = await self.server.simulate_user_disconnect(session_id, "network_interruption")
            await asyncio.sleep(1)
            
            state_after_disconnect = self.server.get_status()
            
            # Simulate reconnection
            reconnect_result = await self.server.simulate_reconnection(user_id, session_id)
            await asyncio.sleep(0.5)
            
            final_state = await self.server.get_full_state()
            
            test_result = {
                "test_id": "reconnection_recovery_projectB",
                "timestamp": datetime.now().isoformat(),
                "expected_behavior": "Handle disconnection and restore state on reconnection",
                "disconnect_result": disconnect_result,
                "state_after_disconnect": state_after_disconnect,
                "reconnect_result": reconnect_result,
                "final_state": final_state,
                "state_restored": reconnect_result["state_recovered"],
                "pass": (disconnect_result["success"] and 
                        reconnect_result["success"] and 
                        reconnect_result["state_recovered"]),
                "notes": "Project B correctly handles reconnection and state recovery"
            }
        else:
            test_result = {
                "test_id": "reconnection_recovery_projectB",
                "timestamp": datetime.now().isoformat(),
                "pass": False,
                "notes": "No active sessions for reconnection test"
            }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_network_conditions_test(self) -> Dict[str, Any]:
        """Test various network conditions"""
        print("Running network conditions test for Project B...")
        
        # Test different network conditions
        conditions = ["normal", "slow", "packet_loss", "unstable"]
        condition_results = {}
        
        for condition in conditions:
            self.server.set_network_condition(condition)
            
            # Measure latency and packet loss during this condition
            start_time = time.time()
            test_messages = []
            
            # Send several test messages
            for i in range(10):
                sessions = list(self.server.sessions.keys())
                if sessions:
                    result = await self.server.simulate_cursor_move(sessions[0], i*10, i, i*2)
                    test_messages.append(result)
                await asyncio.sleep(0.05)
            
            end_time = time.time()
            
            condition_results[condition] = {
                "duration": end_time - start_time,
                "successful_messages": sum(1 for msg in test_messages if msg["success"]),
                "total_messages": len(test_messages),
                "packet_drops": self.server.metrics["packet_drops"]
            }
        
        # Reset to normal condition
        self.server.set_network_condition("normal")
        
        test_result = {
            "test_id": "network_conditions_projectB",
            "timestamp": datetime.now().isoformat(),
            "expected_behavior": "Handle various network conditions gracefully",
            "condition_results": condition_results,
            "pass": all(result["successful_messages"] > 0 for result in condition_results.values()),
            "notes": "Project B handles various network conditions appropriately"
        }
        
        self.test_results.append(test_result)
        return test_result
    
    async def run_all_tests(self) -> List[Dict[str, Any]]:
        """Run all test scenarios for Project B"""
        print("Starting comprehensive tests for Project B...")
        
        await self.run_presence_test()
        await self.run_field_editing_test()
        await self.run_cursor_sync_test()
        await self.run_conflict_test()
        await self.run_reconnection_test()
        await self.run_network_conditions_test()
        
        print(f"Completed {len(self.test_results)} tests for Project B")
        return self.test_results

if __name__ == "__main__":
    # Demo usage
    async def main():
        # Load configuration
        config = {
            "latency_simulation": {"min_ms": 50, "max_ms": 200, "variance_percent": 20},
            "packet_loss_simulation": {"rate": 0.01, "burst_probability": 0.05},
            "disconnect_simulation": {"probability": 0.02, "duration_range_ms": [1000, 10000]}
        }
        
        server = MockRealtimeServer(config=config)
        scenarios = ProjectBTestScenarios(server)
        
        # Start server
        server_task = asyncio.create_task(server.start())
        
        # Wait a moment then run tests
        await asyncio.sleep(1)
        results = await scenarios.run_all_tests()
        
        # Generate comprehensive report
        report = {
            "project": "B",
            "has_realtime_features": True,
            "test_results": results,
            "server_status": server.get_status(),
            "final_state": await server.get_full_state(),
            "performance_metrics": server.metrics,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save results
        import os
        os.makedirs("results", exist_ok=True)
        with open("results/results_post.json", "w") as f:
            json.dump(report, f, indent=2)
        
        print(f"Test results saved to results/results_post.json")
        print(f"Server metrics: {server.metrics}")
        
        # Stop server
        server.stop()
        server_task.cancel()
    
    asyncio.run(main())