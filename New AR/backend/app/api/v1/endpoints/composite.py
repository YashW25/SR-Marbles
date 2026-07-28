from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

from app.models.scene import Scene
from app.services.cache_manager import CacheManager
from app.render.compositor import Compositor
from app.render.composite_models import CompositeConfiguration, CompositeLayer, MaterialProfile

router = APIRouter()
compositor = Compositor()
cache = CacheManager()

@router.post("/{scene_id}/composite", response_model=Dict[str, Any])
async def composite_photorealistic_render(scene_id: str, config: CompositeConfiguration):
    """
    Generate the photorealistic composite.
    """
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    base_dir = cache.get_scene_base_dir(scene_id)
    try:
        composite_layer = await compositor.generate_photorealistic_render(scene, config, base_dir)
        scene.composite_results = composite_layer
        await cache.save_scene(scene)
        
        return {
            "status": "success",
            "message": "Photorealistic render completed",
            "metadata": composite_layer.metadata
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scene_id}/composite", response_model=CompositeLayer)
async def get_composite_layer(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene.composite_results

@router.get("/{scene_id}/composite/maps", response_model=Dict[str, str])
async def get_composite_maps(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    
    res = scene.composite_results
    return {
        "lighting_map": res.lighting_map_path or "",
        "shadow_map": res.shadow_map_path or "",
        "reflection_map": res.reflection_map_path or ""
    }

@router.get("/materials", response_model=List[str])
async def get_materials():
    return [m.value for m in MaterialProfile]

@router.delete("/{scene_id}/composite")
async def delete_composite_layer(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    scene.composite_results = CompositeLayer()
    await cache.save_scene(scene)
    return {"status": "success", "message": "Composite deleted"}
