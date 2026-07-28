from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from app.models.scene import Scene
from app.services.cache_manager import CacheManager
from app.render.renderer import Renderer
from app.render.render_models import RenderConfiguration, RenderLayer

router = APIRouter()
renderer = Renderer()
cache = CacheManager()

@router.post("/{scene_id}/render", response_model=Dict[str, Any])
async def render_tile_layer(scene_id: str, config: RenderConfiguration):
    """
    Render perspective tile layer over the scene.
    """
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    base_dir = cache.get_scene_base_dir(scene_id)
    try:
        render_layer = await renderer.render_scene(scene, config, base_dir)
        scene.render_results = render_layer
        await cache.save_scene(scene)
        
        return {
            "status": "success",
            "message": "Render completed",
            "metadata": render_layer.metadata
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scene_id}/render", response_model=RenderLayer)
async def get_render_layer(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene.render_results

@router.delete("/{scene_id}/render")
async def delete_render_layer(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    scene.render_results = RenderLayer()
    await cache.save_scene(scene)
    return {"status": "success", "message": "Render deleted"}
