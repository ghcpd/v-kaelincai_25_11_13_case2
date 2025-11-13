from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import json
import os

app = FastAPI(title="Project Management - No Indicator")

# Setup templates
templates = Jinja2Templates(directory="src/templates")

# Mount static files
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# Sample data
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
    """Project dashboard - shows all projects"""
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "projects": PROJECTS,
        "page_title": "Project Dashboard"
    })

@app.get("/project/{project_id}", response_class=HTMLResponse)
async def project_detail(request: Request, project_id: str):
    """Project detail page - shows tasks"""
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
    """Task detail page"""
    # Find task across all projects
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
    """Document editing page"""
    document = next((d for d in DOCUMENTS if d["id"] == doc_id), None)
    if not document:
        return HTMLResponse("Document not found", status_code=404)
    
    return templates.TemplateResponse("document_edit.html", {
        "request": request,
        "document": document,
        "page_title": f"Document: {document['title']}"
    })

# API endpoints for testing
@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "has_realtime_features": False}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)