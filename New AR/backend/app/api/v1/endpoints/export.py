from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.cache_manager import CacheManager
from app.render.export_engine import ExportEngine

router = APIRouter()
cache = CacheManager()
export_engine = ExportEngine()

class ExportRequest(BaseModel):
    format: str = "png" # png, jpeg, pdf
    watermark_text: Optional[str] = None
    quality: int = 95
    dpi: int = 300
    
@router.post("/{scene_id}/export")
async def export_scene(scene_id: str, request: ExportRequest, background_tasks: BackgroundTasks):
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    if not scene.composite_results or not scene.composite_results.final_image_path:
        raise HTTPException(status_code=400, detail="Scene has not been rendered yet")
        
    try:
        output_path = await export_engine.generate_export(
            scene=scene, 
            format=request.format,
            watermark_text=request.watermark_text,
            quality=request.quality,
            dpi=request.dpi
        )
        return {"status": "success", "export_url": output_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
