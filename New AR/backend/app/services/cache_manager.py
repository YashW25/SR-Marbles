import json
import logging
from typing import Optional, Dict, Any
from app.models.scene import Scene
from app.services.storage import storage_client

logger = logging.getLogger(__name__)

class CacheManager:
    """Manages retrieving and saving Scene states and AI results."""
    
    BUCKET = "scene_cache"
    
    @classmethod
    async def get_scene(cls, scene_id: str) -> Optional[Scene]:
        """Tries to load a Scene object from storage cache."""
        path = f"{scene_id}/scene.json"
        try:
            # Note: The StorageProvider interface doesn't currently define download_file.
            # For Phase 2, we simulate this or rely on the local disk if it's the local provider.
            # In a real Supabase context, we would use supabase.storage.from_().download()
            
            # Since local storage is the fallback, let's just attempt to read it locally for now
            import os
            from app.core.config import settings
            local_path = os.path.join(settings.LOCAL_STORAGE_DIR, cls.BUCKET, path)
            if os.path.exists(local_path):
                with open(local_path, "r") as f:
                    data = json.load(f)
                    return Scene(**data)
            return None
        except Exception as e:
            logger.warning(f"Cache miss or error for scene {scene_id}: {e}")
            return None
            
    @classmethod
    async def save_scene(cls, scene: Scene) -> str:
        """Persists the Scene JSON to storage."""
        path = f"{scene.id}/scene.json"
        scene_json = scene.model_dump_json().encode("utf-8")
        
        url = await storage_client.upload_file(cls.BUCKET, path, scene_json, "application/json")
        logger.info(f"Saved Scene {scene.id} to cache.")
        return url
        
    @classmethod
    async def save_working_image(cls, scene_id: str, image_bytes: bytes) -> str:
        path = f"{scene_id}/working/normalized.jpg"
        url = await storage_client.upload_file(cls.BUCKET, path, image_bytes, "image/jpeg")
        
        # Verify it actually wrote to disk (if using local storage)
        from app.services.storage import resolve_local_path
        import os
        abs_path = resolve_local_path(url)
        if url.startswith("/static/") and not os.path.exists(abs_path):
            raise RuntimeError(f"CacheManager failed to write working image to disk at {abs_path}")
            
        return url

    @classmethod
    async def save_original_image(cls, scene_id: str, filename: str, image_bytes: bytes) -> str:
        path = f"{scene_id}/original/{filename}"
        return await storage_client.upload_file(cls.BUCKET, path, image_bytes, "image/jpeg")
        
    @classmethod
    async def delete_scene(cls, scene_id: str) -> bool:
        # Simplification: a real implementation would recursively delete the folder
        return await storage_client.delete_file(cls.BUCKET, f"{scene_id}/scene.json")
