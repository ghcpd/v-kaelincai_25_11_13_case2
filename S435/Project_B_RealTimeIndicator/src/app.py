from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import json
import uuid
import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Project Management - Real-Time Collaboration", version="2.0.0")

# Mock data for demonstration
PROJECTS = {
    "proj_1": {
        "id": "proj_1",
        "name": "Website Redesign",
        "description": "Complete overhaul of company website",
        "tasks": ["task_123", "task_456"]
    }
}

TASKS = {
    "task_123": {
        "id": "task_123",
        "title": "Create new homepage design",
        "description": "Design and implement new homepage with modern look",
        "project_id": "proj_1",
        "status": "in_progress",
        "assignee": "kaelin"
    },
    "task_456": {
        "id": "task_456", 
        "title": "Update navigation menu",
        "description": "Redesign navigation to be more user-friendly",
        "project_id": "proj_1",
        "status": "todo",
        "assignee": "maria"
    }
}

DOCUMENTS = {
    "doc_456": {
        "id": "doc_456",
        "title": "Project Requirements Document",
        "content": "# Project Requirements\n\nThis document outlines the key requirements for the website redesign project.\n\n## Goals\n- Improve user experience\n- Modernize visual design\n- Increase conversion rates",
        "project_id": "proj_1"
    }
}

# Real-time collaboration state
class CollaborationManager:
    def __init__(self):
        self.connections: Dict[str, WebSocket] = {}
        self.users: Dict[str, Dict[str, Any]] = {}
        self.editing_sessions: Dict[str, Dict[str, Any]] = {}
        self.cursors: Dict[str, Dict[str, Any]] = {}
        self.page_sessions: Dict[str, List[str]] = {}  # page -> list of user_ids
        
    async def connect_user(self, websocket: WebSocket, user_id: str, user_data: Dict[str, Any]):
        """Connect a user and setup their session"""
        await websocket.accept()
        self.connections[user_id] = websocket
        self.users[user_id] = {
            **user_data,
            "connected_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "status": "online"
        }
        logger.info(f"User {user_id} connected")
        
    def disconnect_user(self, user_id: str):
        """Disconnect a user and cleanup their session"""
        if user_id in self.connections:
            del self.connections[user_id]
        if user_id in self.users:
            del self.users[user_id]
        # Clean up editing sessions
        for session_key in list(self.editing_sessions.keys()):
            if self.editing_sessions[session_key].get("user_id") == user_id:
                del self.editing_sessions[session_key]
        # Clean up cursors
        if user_id in self.cursors:
            del self.cursors[user_id]
        # Clean up page sessions
        for page, users in self.page_sessions.items():
            if user_id in users:
                users.remove(user_id)
        logger.info(f"User {user_id} disconnected")
    
    async def broadcast_to_page(self, page_id: str, message: Dict[str, Any], exclude_user: Optional[str] = None):
        """Broadcast message to all users on a specific page"""
        if page_id not in self.page_sessions:
            return
        
        disconnected_users = []
        for user_id in self.page_sessions[page_id]:
            if exclude_user and user_id == exclude_user:
                continue
            if user_id in self.connections:
                try:
                    await self.connections[user_id].send_text(json.dumps(message))
                except:
                    disconnected_users.append(user_id)
        
        # Clean up disconnected users
        for user_id in disconnected_users:
            self.disconnect_user(user_id)
    
    def join_page(self, user_id: str, page_id: str):
        """Add user to page session"""
        if page_id not in self.page_sessions:
            self.page_sessions[page_id] = []
        if user_id not in self.page_sessions[page_id]:
            self.page_sessions[page_id].append(user_id)
        self.users[user_id]["current_page"] = page_id
    
    def leave_page(self, user_id: str, page_id: str):
        """Remove user from page session"""
        if page_id in self.page_sessions and user_id in self.page_sessions[page_id]:
            self.page_sessions[page_id].remove(user_id)
    
    async def start_editing(self, user_id: str, page_id: str, field: str, cursor_pos: int = 0):
        """Start editing a field"""
        session_key = f"{page_id}:{field}"
        
        # Check for conflicts
        existing_editor = self.editing_sessions.get(session_key)
        if existing_editor and existing_editor["user_id"] != user_id:
            # Conflict detected!
            await self.broadcast_to_page(page_id, {
                "type": "conflict_detected",
                "field": field,
                "users": [existing_editor["user_id"], user_id],
                "timestamp": datetime.now().isoformat()
            })
        
        self.editing_sessions[session_key] = {
            "user_id": user_id,
            "user_name": self.users[user_id]["name"],
            "field": field,
            "page_id": page_id,
            "cursor_pos": cursor_pos,
            "started_at": datetime.now().isoformat()
        }
        
        # Broadcast editing status
        await self.broadcast_to_page(page_id, {
            "type": "edit_started",
            "user_id": user_id,
            "user_name": self.users[user_id]["name"],
            "field": field,
            "cursor_pos": cursor_pos,
            "timestamp": datetime.now().isoformat()
        }, exclude_user=user_id)
    
    async def end_editing(self, user_id: str, page_id: str, field: str):
        """End editing a field"""
        session_key = f"{page_id}:{field}"
        if session_key in self.editing_sessions and self.editing_sessions[session_key]["user_id"] == user_id:
            del self.editing_sessions[session_key]
            
            # Broadcast editing ended
            await self.broadcast_to_page(page_id, {
                "type": "edit_ended",
                "user_id": user_id,
                "field": field,
                "timestamp": datetime.now().isoformat()
            }, exclude_user=user_id)
    
    async def update_cursor(self, user_id: str, page_id: str, cursor_data: Dict[str, Any]):
        """Update cursor position for collaborative editing"""
        self.cursors[user_id] = {
            "user_id": user_id,
            "user_name": self.users[user_id]["name"],
            "color": self.users[user_id]["color"],
            "page_id": page_id,
            **cursor_data,
            "timestamp": datetime.now().isoformat()
        }
        
        # Broadcast cursor update
        await self.broadcast_to_page(page_id, {
            "type": "cursor_update",
            "user_id": user_id,
            "cursor": self.cursors[user_id],
            "timestamp": datetime.now().isoformat()
        }, exclude_user=user_id)
    
    def get_page_state(self, page_id: str) -> Dict[str, Any]:
        """Get current collaboration state for a page"""
        page_users = self.page_sessions.get(page_id, [])
        
        return {
            "page_id": page_id,
            "connected_users": [
                {
                    "user_id": uid,
                    **self.users[uid]
                } for uid in page_users if uid in self.users
            ],
            "editing_sessions": {
                key: session for key, session in self.editing_sessions.items()
                if session["page_id"] == page_id
            },
            "cursors": {
                uid: cursor for uid, cursor in self.cursors.items()
                if cursor["page_id"] == page_id
            },
            "timestamp": datetime.now().isoformat()
        }

# Global collaboration manager
collaboration = CollaborationManager()

templates = Jinja2Templates(directory="src/templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "projects": PROJECTS})

@app.get("/project/{project_id}", response_class=HTMLResponse)
async def project_detail(request: Request, project_id: str):
    project = PROJECTS.get(project_id)
    if not project:
        return HTMLResponse("Project not found", status_code=404)
    
    project_tasks = {task_id: task for task_id, task in TASKS.items() if task.get("project_id") == project_id}
    
    return templates.TemplateResponse("project_detail.html", {
        "request": request,
        "project": project,
        "tasks": project_tasks
    })

@app.get("/task/{task_id}", response_class=HTMLResponse)
async def task_detail(request: Request, task_id: str):
    task = TASKS.get(task_id)
    if not task:
        return HTMLResponse("Task not found", status_code=404)
    
    return templates.TemplateResponse("task_detail.html", {
        "request": request,
        "task": task
    })

@app.get("/document/{doc_id}", response_class=HTMLResponse)
async def document_view(request: Request, doc_id: str):
    document = DOCUMENTS.get(doc_id)
    if not document:
        return HTMLResponse("Document not found", status_code=404)
    
    return templates.TemplateResponse("document_view.html", {
        "request": request,
        "document": document
    })

# WebSocket endpoint for real-time collaboration
@app.websocket("/ws/{page_id}")
async def websocket_endpoint(websocket: WebSocket, page_id: str):
    """WebSocket endpoint for real-time collaboration"""
    user_id = None
    try:
        await websocket.accept()
        
        # Wait for initial connection message
        data = await websocket.receive_text()
        message = json.loads(data)
        
        if message.get("action") == "connect":
            user_id = message.get("user_id") or f"user_{int(time.time())}"
            user_data = message.get("user_data", {})
            
            # Set default user data
            user_data.setdefault("name", f"User {user_id}")
            user_data.setdefault("color", "#2196f3")
            user_data.setdefault("avatar", "/avatars/default.png")
            
            await collaboration.connect_user(websocket, user_id, user_data)
            collaboration.join_page(user_id, page_id)
            
            # Send initial state
            initial_state = collaboration.get_page_state(page_id)
            await websocket.send_text(json.dumps({
                "type": "initial_state",
                "state": initial_state,
                "your_user_id": user_id
            }))
            
            # Notify others of new user
            await collaboration.broadcast_to_page(page_id, {
                "type": "user_joined",
                "user": {
                    "user_id": user_id,
                    **user_data
                },
                "timestamp": datetime.now().isoformat()
            }, exclude_user=user_id)
        
        # Handle subsequent messages
        async for raw_message in websocket:
            try:
                message = json.loads(raw_message)
                action = message.get("action")
                
                if action == "edit_start":
                    await collaboration.start_editing(
                        user_id, page_id, 
                        message.get("field"), 
                        message.get("cursor_pos", 0)
                    )
                
                elif action == "edit_end":
                    await collaboration.end_editing(
                        user_id, page_id, 
                        message.get("field")
                    )
                
                elif action == "cursor_move":
                    await collaboration.update_cursor(
                        user_id, page_id,
                        message.get("cursor", {})
                    )
                
                elif action == "heartbeat":
                    # Update last activity
                    if user_id in collaboration.users:
                        collaboration.users[user_id]["last_activity"] = datetime.now().isoformat()
                
                # Send acknowledgment
                await websocket.send_text(json.dumps({
                    "type": "ack",
                    "action": action,
                    "timestamp": datetime.now().isoformat()
                }))
                
            except json.JSONDecodeError:
                logger.error("Invalid JSON received")
            except Exception as e:
                logger.error(f"Error processing message: {e}")
    
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    
    finally:
        if user_id:
            collaboration.leave_page(user_id, page_id)
            # Notify others of user leaving
            await collaboration.broadcast_to_page(page_id, {
                "type": "user_left",
                "user_id": user_id,
                "timestamp": datetime.now().isoformat()
            })
            collaboration.disconnect_user(user_id)

# API endpoints for testing and integration
@app.get("/api/projects")
async def get_projects():
    return PROJECTS

@app.get("/api/tasks")
async def get_tasks():
    return TASKS

@app.get("/api/collaboration/state/{page_id}")
async def get_collaboration_state(page_id: str):
    """Get current collaboration state for a page"""
    return collaboration.get_page_state(page_id)

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy", 
        "version": "2.0.0", 
        "features": {
            "real_time_collaboration": True,
            "presence_indicators": True,
            "cursor_sync": True,
            "conflict_detection": True
        },
        "active_connections": len(collaboration.connections),
        "active_pages": len(collaboration.page_sessions)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)