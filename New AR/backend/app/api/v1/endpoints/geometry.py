from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from typing import Dict, Any

from app.models.scene import Scene
from app.services.cache_manager import CacheManager
from app.ai.geometry_engine import GeometryEngine
from app.ai.geometry_models import GeometryPackage

router = APIRouter()
engine = GeometryEngine()
cache = CacheManager()

@router.post("/{scene_id}/geometry", response_model=Dict[str, Any])
async def generate_geometry(scene_id: str):
    """
    Generate geometry for a processed scene.
    """
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    # In a real app we'd dispatch to a background worker
    base_dir = cache.get_scene_base_dir(scene_id)
    try:
        geometry = await engine.generate_geometry_package(scene, base_dir)
        scene.geometry = geometry
        await cache.save_scene(scene)
        
        return {
            "status": "success",
            "message": "Geometry generated",
            "metadata": geometry.metadata
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scene_id}/geometry", response_model=GeometryPackage)
async def get_geometry(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene.geometry

@router.delete("/{scene_id}/geometry")
async def delete_geometry(scene_id: str):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    scene.geometry = GeometryPackage()
    await cache.save_scene(scene)
    return {"status": "success", "message": "Geometry deleted"}
