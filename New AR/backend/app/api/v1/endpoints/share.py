from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import uuid
import time
from app.services.cache_manager import CacheManager

router = APIRouter()
cache = CacheManager()

# In-memory store for shared tokens
# Maps token -> { "scene_id": str, "expires_at": float }
SHARED_LINKS = {}

@router.post("/{scene_id}/share")
async def share_project(scene_id: str, expiration_hours: int = 24):
    """Generates a shareable token for a project."""
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    token = str(uuid.uuid4())
    expires_at = time.time() + (expiration_hours * 3600)
    
    SHARED_LINKS[token] = {
        "scene_id": scene_id,
        "expires_at": expires_at
    }
    
    return {
        "status": "success", 
        "share_token": token, 
        "expires_at": expires_at,
        "share_url": f"/shared/{token}"
    }

@router.get("/shared/{token}")
async def get_shared_project(token: str):
    """Retrieves a read-only view of a shared project."""
    if token not in SHARED_LINKS:
        raise HTTPException(status_code=404, detail="Invalid or expired share link")
        
    link_data = SHARED_LINKS[token]
    if time.time() > link_data["expires_at"]:
        del SHARED_LINKS[token]
        raise HTTPException(status_code=403, detail="Share link has expired")
        
    scene_id = link_data["scene_id"]
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Original scene has been deleted")
        
    # Return a read-only subset of the scene data
    return {
        "id": scene.id,
        "original_image": scene.original_image_path,
        "final_render": scene.composite_results.final_image_path if scene.composite_results else None,
        "history_count": len(scene.history)
    }
