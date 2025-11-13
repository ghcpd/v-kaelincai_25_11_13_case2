"""
Mock server for Project A - Baseline Implementation
This server simulates the absence of real-time collaboration features
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional
import websockets
import websockets.server
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BaselineMockServer:
    """Mock server that simulates baseline behavior - no real-time collaboration"""
    
    def __init__(self, port: int = 8765):
        self.port = port
        self.clients: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.server = None
        
        # Baseline: No real-time state tracking
        self.connected_users = {}
        self.editing_sessions = {}
        self.cursors = {}
    
    async def start(self):
        """Start the mock WebSocket server"""
        logger.info(f"Starting baseline mock server on port {self.port}")
        self.server = await websockets.serve(
            self.handle_connection,
            "localhost",
            self.port
        )
        logger.info("Baseline mock server started")
    
    async def stop(self):
        """Stop the server"""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            logger.info("Baseline mock server stopped")
    
    async def handle_connection(self, websocket, path):
        """Handle WebSocket connections - baseline does minimal processing"""
        client_id = f"client_{len(self.clients)}"
        self.clients[client_id] = websocket
        
        logger.info(f"Baseline: Client {client_id} connected (no collaboration features)")
        
        try:
            async for message in websocket:
                await self.handle_message(client_id, message)
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Baseline: Client {client_id} disconnected")
        finally:
            if client_id in self.clients:
                del self.clients[client_id]
    
    async def handle_message(self, client_id: str, message: str):
        """Handle incoming messages - baseline responds with minimal/no data"""
        try:
            data = json.loads(message)
            action = data.get("action")
            
            logger.info(f"Baseline: Received action '{action}' from {client_id} (ignoring)")
            
            # Baseline behavior: acknowledge but don't process collaboration
            response = {
                "type": "ack",
                "action": action,
                "timestamp": datetime.now().isoformat(),
                "collaboration_enabled": False,
                "message": f"Baseline: Action '{action}' acknowledged but not processed"
            }
            
            # Send acknowledgment back to sender only
            if client_id in self.clients:
                await self.clients[client_id].send(json.dumps(response))
                
        except json.JSONDecodeError:
            logger.error(f"Baseline: Invalid JSON from {client_id}")
        except Exception as e:
            logger.error(f"Baseline: Error handling message: {e}")
    
    def get_state(self) -> dict:
        """Get current server state - always empty in baseline"""
        return {
            "collaboration_enabled": False,
            "connected_clients": len(self.clients),
            "users": {},
            "editing_sessions": {},
            "cursors": {},
            "conflicts": []
        }

class ConfigurableMockServer(BaselineMockServer):
    """Enhanced mock server that can simulate network conditions"""
    
    def __init__(self, port: int = 8765, config: Optional[dict] = None):
        super().__init__(port)
        self.config = config or {
            "latency_ms": 0,
            "jitter_ms": 0,
            "packet_loss_rate": 0.0,
            "disconnect_probability": 0.0
        }
    
    async def handle_message(self, client_id: str, message: str):
        """Handle messages with simulated network conditions"""
        
        # Simulate packet loss
        import random
        if random.random() < self.config.get("packet_loss_rate", 0):
            logger.info(f"Mock: Simulating packet loss for {client_id}")
            return
        
        # Simulate latency and jitter
        base_latency = self.config.get("latency_ms", 0) / 1000.0
        jitter = self.config.get("jitter_ms", 0) / 1000.0
        total_delay = base_latency + (random.random() * jitter)
        
        if total_delay > 0:
            await asyncio.sleep(total_delay)
        
        # Simulate random disconnections
        if random.random() < self.config.get("disconnect_probability", 0):
            logger.info(f"Mock: Simulating disconnect for {client_id}")
            if client_id in self.clients:
                await self.clients[client_id].close()
            return
        
        # Process message normally
        await super().handle_message(client_id, message)

async def run_baseline_server(port: int = 8765, config: Optional[dict] = None):
    """Run the baseline mock server"""
    if config:
        server = ConfigurableMockServer(port, config)
    else:
        server = BaselineMockServer(port)
    
    await server.start()
    
    try:
        # Keep server running
        await asyncio.Future()  # Run forever
    except KeyboardInterrupt:
        logger.info("Shutting down baseline mock server")
    finally:
        await server.stop()

if __name__ == "__main__":
    import sys
    
    port = 8765
    config_file = None
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    if len(sys.argv) > 2:
        config_file = sys.argv[2]
    
    config = None
    if config_file:
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
        except FileNotFoundError:
            logger.warning(f"Config file {config_file} not found, using defaults")
    
    asyncio.run(run_baseline_server(port, config))