import os
import uuid
import shutil
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.models.scene import Scene
from app.services.cache_manager import CacheManager
from app.core.config import settings

class ProjectManager:
    def __init__(self):
        self.cache = CacheManager()
        self.projects_dir = os.path.join(settings.LOCAL_STORAGE_DIR, self.cache.BUCKET)
        
    async def list_projects(self) -> List[Dict[str, Any]]:
        projects = []
        if not os.path.exists(self.projects_dir):
            return projects
            
        for scene_id in os.listdir(self.projects_dir):
            if os.path.isdir(os.path.join(self.projects_dir, scene_id)):
                scene = await self.cache.get_scene(scene_id)
                if scene:
                    projects.append({
                        "id": scene.id,
                        "created_at": scene.upload_timestamp.isoformat() if scene.upload_timestamp else None,
                        "history_count": len(scene.history),
                        "status": scene.status
                    })
        return projects
        
    async def duplicate_project(self, source_id: str) -> Optional[Scene]:
        source_scene = await self.cache.get_scene(source_id)
        if not source_scene:
            return None
            
        new_id = str(uuid.uuid4())
        source_dir = os.path.join(self.projects_dir, source_id)
        new_dir = os.path.join(self.projects_dir, new_id)
        
        # Copy files
        if os.path.exists(source_dir):
            shutil.copytree(source_dir, new_dir)
            
        # Update IDs inside JSON
        new_scene = source_scene.model_copy()
        new_scene.id = new_id
        
        def replace_paths(obj):
            if isinstance(obj, str):
                return obj.replace(source_id, new_id)
            elif isinstance(obj, dict):
                return {k: replace_paths(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_paths(i) for i in obj]
            return obj
            
        # Paths are stored in ai_results, geometry, composite_results, etc.
        # This naive deep copy + replacement ensures file URLs point to new dir
        new_scene_dict = new_scene.model_dump()
        new_scene_dict = replace_paths(new_scene_dict)
        
        from app.models.scene import Scene
        new_scene = Scene(**new_scene_dict)
        
        await self.cache.save_scene(new_scene)
        return new_scene
        
    async def delete_project(self, scene_id: str) -> bool:
        target_dir = os.path.join(self.projects_dir, scene_id)
        if os.path.exists(target_dir):
            shutil.rmtree(target_dir)
            return True
        return False
