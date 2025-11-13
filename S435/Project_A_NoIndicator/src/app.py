from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import json
import uuid

app = FastAPI(title="Project Management - Baseline", version="1.0.0")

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

# API endpoints for testing
@app.get("/api/projects")
async def get_projects():
    return PROJECTS

@app.get("/api/tasks")
async def get_tasks():
    return TASKS

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0", "features": {"real_time_collaboration": False}}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)