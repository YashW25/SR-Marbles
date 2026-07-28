import os
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any

from app.services.cache_manager import CacheManager
from app.ai.analyzer import SceneAnalyzer
from app.models.scene import SceneState
from app.core.config import settings

router = APIRouter()
analyzer = SceneAnalyzer()

@router.post("/{scene_id}/analyze")
async def analyze_scene(scene_id: str, background_tasks: BackgroundTasks):
    """
    Triggers the AI pipeline manually for a scene.
    """
    scene = await CacheManager.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    if scene.status not in [SceneState.AI_READY, SceneState.CACHED]:
        raise HTTPException(status_code=400, detail="Scene is not ready for AI processing.")
        
    try:
        base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene_id)
        
        # In a real system, this would be enqueued in the BackgroundTasks.
        # For Phase 3, we await it directly so the API can return the final result.
        analysis = await analyzer.analyze_scene(scene, base_dir)
        
        # Save JSON results
        analysis_json = analysis.model_dump_json()
        analysis_path = os.path.join(base_dir, "analysis", "analysis.json")
        with open(analysis_path, "w") as f:
            f.write(analysis_json)
            
        scene.ai_results = json.loads(analysis_json)
        scene.transition_state(SceneState.COMPLETED, "AI Scene Understanding Complete")
        await CacheManager.save_scene(scene)
        
        return {"status": "success", "analysis": scene.ai_results}
        
    except Exception as e:
        scene.add_error(f"AI_PIPELINE_ERROR: {str(e)}")
        await CacheManager.save_scene(scene)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{scene_id}/analysis")
async def get_scene_analysis(scene_id: str):
    """Get the combined structured JSON."""
    scene = await CacheManager.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    if scene.status != SceneState.COMPLETED:
        raise HTTPException(status_code=400, detail="Analysis is not completed yet.")
        
    return scene.ai_results
