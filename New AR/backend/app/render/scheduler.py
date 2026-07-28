import asyncio
import os
from typing import Dict, Optional
import traceback
import copy

from app.models.scene import Scene
from app.render.render_models import RenderConfiguration
from app.render.composite_models import CompositeConfiguration
from app.render.dependency_graph import DependencyGraphEngine
from app.services.cache_manager import CacheManager
from app.render.cache_models import RenderHistoryNode

class RenderScheduler:
    """
    Manages background rendering tasks and coordinates the Dependency Graph.
    Cancels obsolete renders if a user makes rapid changes.
    """
    def __init__(self):
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self.engine = DependencyGraphEngine()
        self.cache_manager = CacheManager()
        
    def _save_history(self, scene: Scene, r_config: RenderConfiguration, c_config: CompositeConfiguration):
        # Truncate future history if we are currently undid
        if scene.current_history_index < len(scene.history) - 1 and scene.current_history_index >= 0:
            scene.history = scene.history[:scene.current_history_index + 1]
            
        from datetime import datetime
        node = {
            "timestamp": datetime.utcnow().isoformat(),
            "render_config": r_config.model_dump(),
            "composite_config": c_config.model_dump()
        }
        scene.history.append(node)
        
        # Limit to 50
        if len(scene.history) > 50:
            scene.history.pop(0)
            
        scene.current_history_index = len(scene.history) - 1

    async def schedule_incremental_render(self, scene_id: str, r_config: RenderConfiguration, c_config: CompositeConfiguration, save_history: bool = True):
        # Cancel any running task for this scene
        if scene_id in self.active_tasks:
            task = self.active_tasks[scene_id]
            if not task.done():
                task.cancel()
                
        # Create a new background task
        task = asyncio.create_task(self._run_render(scene_id, r_config, c_config, save_history))
        self.active_tasks[scene_id] = task
        
        # Await completion if we want this to be synchronous.
        # For a truly non-blocking queue, we could just return the task ID.
        # But we'll await it here for API simplicity and rely on the frontend to just await the response.
        # Alternatively, we can return immediately and let the background task update the Scene object.
        try:
            await task
        except asyncio.CancelledError:
            # The task was cancelled by a newer request. 
            # We catch it here so we don't drop the HTTP connection for the previous request.
            pass
        return
        
    async def _run_render(self, scene_id: str, r_config: RenderConfiguration, c_config: CompositeConfiguration, save_history: bool):
        try:
            scene = await self.cache_manager.get_scene(scene_id)
            if not scene:
                return
                
            from app.core.config import settings
            base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, self.cache_manager.BUCKET, scene_id)
            
            if save_history:
                self._save_history(scene, r_config, c_config)
            
            await self.engine.execute_incremental_render(scene, r_config, c_config, base_dir)
            await self.cache_manager.save_scene(scene)
            
        except asyncio.CancelledError:
            # Task was cancelled by a newer request
            pass
        except Exception as e:
            print(f"Render Error for {scene_id}: {e}")
            traceback.print_exc()
            raise e
