from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from pydantic import BaseModel

from app.services.cache_manager import CacheManager
from app.render.scheduler import RenderScheduler
from app.render.render_models import RenderConfiguration
from app.render.composite_models import CompositeConfiguration

router = APIRouter()
cache = CacheManager()
scheduler = RenderScheduler()

class InteractiveRequest(BaseModel):
    render_config: RenderConfiguration
    composite_config: CompositeConfiguration

@router.post("/{scene_id}/interactive/render", response_model=Dict[str, Any])
async def interactive_render(scene_id: str, request: InteractiveRequest):
    """
    Submits an incremental render request. If another is running, it cancels it.
    """
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    try:
        await scheduler.schedule_incremental_render(scene_id, request.render_config, request.composite_config, save_history=True)
    except Exception as e:
        from app.core.exceptions import DomainException
        from fastapi.responses import JSONResponse
        import traceback
        
        if isinstance(e, DomainException):
            error_details = {
                "success": False,
                "stage": "Render Pipeline",
                "message": str(e),
                "code": e.code if hasattr(e, 'code') else "DOMAIN_ERROR",
                "details": getattr(e, 'details', None)
            }
            return JSONResponse(status_code=400, content={"error": error_details})
            
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "stage": "Render Pipeline",
                "message": str(e),
                "details": traceback.format_exc()
            }
        )
    
    # Refetch scene to get latest results
    scene = await cache.get_scene(scene_id)
    return {
        "status": "success",
        "layer_image_path": scene.composite_results.final_image_path,
        "history_index": scene.current_history_index
    }

@router.post("/{scene_id}/interactive/undo", response_model=Dict[str, Any])
async def interactive_undo(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    if scene.current_history_index <= 0:
        return {"status": "success", "message": "At beginning of history"}
        
    scene.current_history_index -= 1
    node = scene.history[scene.current_history_index]
    
    r_config = RenderConfiguration(**node["render_config"])
    c_config = CompositeConfiguration(**node["composite_config"])
    
    # Render from history (don't push new history)
    await scheduler.schedule_incremental_render(scene_id, r_config, c_config, save_history=False)
    
    scene = await cache.get_scene(scene_id)
    scene.current_history_index = scene.current_history_index - 1 # Fix because the render might not save it right if not told
    # Wait, schedule_incremental_render gets the scene, modifies and saves it, but doesn't change index if save_history=False.
    # Actually, we need to explicitly save the decremented index.
    scene.current_history_index = scene.current_history_index # Keep the one we set
    await cache.save_scene(scene)
    
    return {
        "status": "success",
        "layer_image_path": scene.composite_results.final_image_path,
        "history_index": scene.current_history_index
    }

@router.post("/{scene_id}/interactive/redo", response_model=Dict[str, Any])
async def interactive_redo(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    if scene.current_history_index >= len(scene.history) - 1:
        return {"status": "success", "message": "At end of history"}
        
    scene.current_history_index += 1
    node = scene.history[scene.current_history_index]
    r_config = RenderConfiguration(**node["render_config"])
    c_config = CompositeConfiguration(**node["composite_config"])
    
    await scheduler.schedule_incremental_render(scene_id, r_config, c_config, save_history=False)
    
    scene = await cache.get_scene(scene_id)
    scene.current_history_index = scene.current_history_index
    await cache.save_scene(scene)
    
    return {
        "status": "success",
        "layer_image_path": scene.composite_results.final_image_path,
        "history_index": scene.current_history_index
    }
