from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import json
import asyncio
from datetime import datetime
from typing import Dict, List, Any
import uuid

app = FastAPI(title="Project Management - Real-Time Collaboration")

# Setup templates
templates = Jinja2Templates(directory="src/templates")

# Mount static files
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# Real-time collaboration state
class CollaborationManager:
    def __init__(self):
        self.connections: Dict[str, WebSocket] = {}
        self.user_sessions: Dict[str, Dict[str, Any]] = {}
        self.editing_sessions: Dict[str, Dict[str, Any]] = {}
        self.cursor_positions: Dict[str, Dict[str, Any]] = {}
        
    async def connect(self, websocket: WebSocket, user_id: str, user_data: Dict[str, Any]):
        """Handle user connection"""
        await websocket.accept()
        session_id = str(uuid.uuid4())
        
        self.connections[session_id] = websocket
        self.user_sessions[session_id] = {
            "user_id": user_id,
            "user_data": user_data,
            "connected_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat()
        }
        
        # Broadcast presence update
        await self.broadcast_presence_update()
        
        return session_id
    
    async def disconnect(self, session_id: str):
        """Handle user disconnection"""
        if session_id in self.connections:
            del self.connections[session_id]
        if session_id in self.user_sessions:
            del self.user_sessions[session_id]
        
        # Clean up editing sessions for this user
        to_remove = []
        for edit_key, edit_data in self.editing_sessions.items():
            if edit_data.get("session_id") == session_id:
                to_remove.append(edit_key)
        
        for key in to_remove:
            del self.editing_sessions[key]
        
        # Clean up cursor positions
        if session_id in self.cursor_positions:
            del self.cursor_positions[session_id]
        
        # Broadcast updates
        await self.broadcast_presence_update()
        await self.broadcast_editing_update()
        await self.broadcast_cursor_update()
    
    async def handle_edit_start(self, session_id: str, field: str, page: str, cursor_pos: int = 0):
        """Handle edit start event"""
        edit_key = f"{page}:{field}"
        
        # Check for conflicts
        existing_edit = self.editing_sessions.get(edit_key)
        conflict_detected = existing_edit and existing_edit["session_id"] != session_id
        
        self.editing_sessions[edit_key] = {
            "session_id": session_id,
            "user_id": self.user_sessions[session_id]["user_id"],
            "user_name": self.user_sessions[session_id]["user_data"]["name"],
            "field": field,
            "page": page,
            "started_at": datetime.now().isoformat(),
            "cursor_pos": cursor_pos,
            "conflict": conflict_detected
        }
        
        await self.broadcast_editing_update()
        
        if conflict_detected:
            await self.broadcast_conflict_detected(edit_key, session_id, existing_edit)
    
    async def handle_edit_end(self, session_id: str, field: str, page: str):
        """Handle edit end event"""
        edit_key = f"{page}:{field}"
        
        if edit_key in self.editing_sessions:
            edit_data = self.editing_sessions[edit_key]
            if edit_data["session_id"] == session_id:
                del self.editing_sessions[edit_key]
        
        await self.broadcast_editing_update()
    
    async def handle_cursor_move(self, session_id: str, pos: int, line: int = 0, col: int = 0):
        """Handle cursor movement"""
        if session_id in self.user_sessions:
            user_data = self.user_sessions[session_id]
            self.cursor_positions[session_id] = {
                "user_id": user_data["user_id"],
                "user_name": user_data["user_data"]["name"],
                "color": user_data["user_data"]["color"],
                "pos": pos,
                "line": line,
                "col": col,
                "timestamp": datetime.now().isoformat()
            }
            
            await self.broadcast_cursor_update()
    
    async def broadcast_presence_update(self):
        """Broadcast presence update to all connected users"""
        online_users = []
        for session_data in self.user_sessions.values():
            user_info = {
                "user_id": session_data["user_id"],
                "name": session_data["user_data"]["name"],
                "avatar": session_data["user_data"]["avatar"],
                "color": session_data["user_data"]["color"]
            }
            if user_info not in online_users:
                online_users.append(user_info)
        
        message = {
            "type": "presence_update",
            "online_users": online_users,
            "online_count": len(online_users),
            "timestamp": datetime.now().isoformat()
        }
        
        await self.broadcast_to_all(message)
    
    async def broadcast_editing_update(self):
        """Broadcast editing status update"""
        editing_status = {}
        for edit_key, edit_data in self.editing_sessions.items():
            editing_status[edit_data["field"]] = {
                "user_name": edit_data["user_name"],
                "user_id": edit_data["user_id"],
                "started_at": edit_data["started_at"],
                "conflict": edit_data.get("conflict", False)
            }
        
        message = {
            "type": "editing_update",
            "editing_status": editing_status,
            "timestamp": datetime.now().isoformat()
        }
        
        await self.broadcast_to_all(message)
    
    async def broadcast_cursor_update(self):
        """Broadcast cursor position updates"""
        cursors = list(self.cursor_positions.values())
        
        message = {
            "type": "cursor_update",
            "cursors": cursors,
            "timestamp": datetime.now().isoformat()
        }
        
        await self.broadcast_to_all(message)
    
    async def broadcast_conflict_detected(self, edit_key: str, new_session_id: str, existing_edit: Dict):
        """Broadcast conflict detection"""
        new_user = self.user_sessions[new_session_id]["user_data"]["name"]
        existing_user = existing_edit["user_name"]
        
        message = {
            "type": "conflict_detected",
            "field": existing_edit["field"],
            "users": [existing_user, new_user],
            "edit_key": edit_key,
            "timestamp": datetime.now().isoformat()
        }
        
        await self.broadcast_to_all(message)
    
    async def broadcast_to_all(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        disconnected = []
        
        for session_id, websocket in self.connections.items():
            try:
                await websocket.send_text(json.dumps(message))
            except:
                disconnected.append(session_id)
        
        # Clean up disconnected sessions
        for session_id in disconnected:
            await self.disconnect(session_id)

# Global collaboration manager
collaboration_manager = CollaborationManager()

# Sample data (same as Project A)
PROJECTS = [
    {
        "id": "PRJ-001",
        "name": "Website Redesign",
        "description": "Complete redesign of company website",
        "tasks": [
            {
                "id": "TASK-123",
                "title": "Create wireframes",
                "description": "Design initial wireframes for all main pages",
                "status": "in_progress",
                "assignee": "kaelin"
            },
            {
                "id": "TASK-456", 
                "title": "Implement responsive layout",
                "description": "Build responsive CSS grid layout",
                "status": "todo",
                "assignee": "maria"
            }
        ]
    }
]

DOCUMENTS = [
    {
        "id": "DOC-456",
        "title": "Technical Specification",
        "content": "This document outlines the technical requirements for the website redesign project.\n\nKey Requirements:\n1. Responsive design\n2. Accessibility compliance\n3. Fast loading times\n4. Modern browser compatibility\n\nImplementation Notes:\nUse CSS Grid for layout structure.\nImplement lazy loading for images.\nEnsure WCAG 2.1 AA compliance.",
        "project_id": "PRJ-001"
    }
]

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Project dashboard with real-time collaboration"""
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "projects": PROJECTS,
        "page_title": "Project Dashboard"
    })

@app.get("/project/{project_id}", response_class=HTMLResponse)
async def project_detail(request: Request, project_id: str):
    """Project detail page with real-time collaboration"""
    project = next((p for p in PROJECTS if p["id"] == project_id), None)
    if not project:
        return HTMLResponse("Project not found", status_code=404)
    
    return templates.TemplateResponse("project_detail.html", {
        "request": request,
        "project": project,
        "page_title": f"Project: {project['name']}"
    })

@app.get("/task/{task_id}", response_class=HTMLResponse) 
async def task_detail(request: Request, task_id: str):
    """Task detail page with real-time collaboration"""
    task = None
    project = None
    for p in PROJECTS:
        for t in p["tasks"]:
            if t["id"] == task_id:
                task = t
                project = p
                break
        if task:
            break
    
    if not task:
        return HTMLResponse("Task not found", status_code=404)
    
    return templates.TemplateResponse("task_detail.html", {
        "request": request,
        "task": task,
        "project": project,
        "page_title": f"Task: {task['title']}"
    })

@app.get("/document/{doc_id}", response_class=HTMLResponse)
async def document_edit(request: Request, doc_id: str):
    """Document editing page with real-time collaboration"""
    document = next((d for d in DOCUMENTS if d["id"] == doc_id), None)
    if not document:
        return HTMLResponse("Document not found", status_code=404)
    
    return templates.TemplateResponse("document_edit.html", {
        "request": request,
        "document": document,
        "page_title": f"Document: {document['title']}"
    })

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time collaboration"""
    session_id = None
    try:
        # Extract user data from query params or use defaults
        user_data = {
            "id": user_id,
            "name": user_id.replace("_", " ").title(),
            "avatar": f"https://api.dicebear.com/7.x/avataaars/svg?seed={user_id}",
            "color": {"kaelin": "#3b82f6", "maria": "#ef4444", "alex": "#10b981"}.get(user_id, "#6b7280")
        }
        
        session_id = await collaboration_manager.connect(websocket, user_id, user_data)
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            message_type = message.get("type")
            
            if message_type == "edit_start":
                await collaboration_manager.handle_edit_start(
                    session_id, 
                    message["field"], 
                    message["page"],
                    message.get("cursor_pos", 0)
                )
            elif message_type == "edit_end":
                await collaboration_manager.handle_edit_end(
                    session_id,
                    message["field"],
                    message["page"]
                )
            elif message_type == "cursor_move":
                await collaboration_manager.handle_cursor_move(
                    session_id,
                    message["pos"],
                    message.get("line", 0),
                    message.get("col", 0)
                )
            elif message_type == "heartbeat":
                # Update last activity
                if session_id in collaboration_manager.user_sessions:
                    collaboration_manager.user_sessions[session_id]["last_activity"] = datetime.now().isoformat()
            
    except WebSocketDisconnect:
        if session_id:
            await collaboration_manager.disconnect(session_id)

# API endpoints
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy", 
        "has_realtime_features": True,
        "active_connections": len(collaboration_manager.connections),
        "online_users": len(collaboration_manager.user_sessions)
    }

@app.get("/api/collaboration/status")
async def collaboration_status():
    """Get current collaboration status"""
    online_users = []
    for session_data in collaboration_manager.user_sessions.values():
        user_info = {
            "user_id": session_data["user_id"],
            "name": session_data["user_data"]["name"],
            "avatar": session_data["user_data"]["avatar"],
            "color": session_data["user_data"]["color"]
        }
        if user_info not in online_users:
            online_users.append(user_info)
    
    editing_status = {}
    for edit_key, edit_data in collaboration_manager.editing_sessions.items():
        editing_status[edit_data["field"]] = {
            "user_name": edit_data["user_name"],
            "user_id": edit_data["user_id"],
            "started_at": edit_data["started_at"],
            "conflict": edit_data.get("conflict", False)
        }
    
    return {
        "online_users": online_users,
        "editing_status": editing_status,
        "cursor_positions": list(collaboration_manager.cursor_positions.values()),
        "active_connections": len(collaboration_manager.connections)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)