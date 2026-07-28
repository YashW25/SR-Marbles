from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel
from app.services.project_manager import ProjectManager

router = APIRouter()
project_manager = ProjectManager()

class ProjectResponse(BaseModel):
    id: str
    created_at: str
    history_count: int
    status: str

@router.get("/", response_model=List[ProjectResponse])
async def list_projects():
    """Lists all saved projects."""
    projects = await project_manager.list_projects()
    return projects

@router.post("/{scene_id}/duplicate")
async def duplicate_project(scene_id: str):
    """Duplicates an existing project to a new isolated copy."""
    new_scene = await project_manager.duplicate_project(scene_id)
    if not new_scene:
        raise HTTPException(status_code=404, detail="Source project not found")
    return {"status": "success", "new_project_id": new_scene.id}

@router.delete("/{scene_id}")
async def delete_project(scene_id: str):
    """Deletes a project and all its cached files."""
    success = await project_manager.delete_project(scene_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "success"}
