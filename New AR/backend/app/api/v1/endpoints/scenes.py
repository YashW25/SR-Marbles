from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from typing import List, Dict, Any
import uuid

from app.models.scene import Scene, SceneState
from app.core.pipeline import PipelineManager
from app.services.cache_manager import CacheManager
from app.schemas.error import ErrorResponse
from app.services.jobs import JobManager

router = APIRouter()
pipeline = PipelineManager()

@router.post("", response_model=Scene)
async def upload_scene(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    """
    Upload a new scene image and start the processing pipeline.
    """
    file_bytes = await file.read()
    
    # Initialize Scene
    scene = Scene()
    orig_url = await CacheManager.save_original_image(scene.id, file.filename, file_bytes)
    scene.original_image_path = orig_url
    
    # Verify Upload
    import os
    import cv2
    import logging
    from app.services.storage import resolve_local_path
    
    logger = logging.getLogger(__name__)
    abs_path = resolve_local_path(orig_url)
    
    logger.info(f"Uploaded image path: {abs_path}")
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=400, detail=f"Failed to save uploaded image. File not found: {abs_path}")
        
    file_size = os.path.getsize(abs_path)
    logger.info(f"Image size: {file_size} bytes")
    if file_size == 0:
        raise HTTPException(status_code=400, detail="Uploaded image is empty (0 bytes).")
        
    test_read = cv2.imread(abs_path)
    if test_read is None:
        raise HTTPException(status_code=400, detail="OpenCV failed to read the uploaded image. Invalid format or corrupted.")
    logger.info("OpenCV read success: True")
    
    # Run the pipeline synchronously for validation/metadata/preprocessing
    # (In a highly concurrent production setting, you might offload even this to a queue, 
    # but the prompt implies returning the initial state tracking.)
    try:
        scene = await pipeline.process_new_upload(scene, file_bytes)
        
        # Enqueue AI jobs for Phase 4
        JobManager.enqueue(background_tasks, pipeline.execute_ai_modules, scene)
        
        return scene
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{scene_id}", response_model=Scene)
async def get_scene(scene_id: str):
    """Get the current state and data of a scene."""
    scene = await CacheManager.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene

@router.get("/{scene_id}/metadata", response_model=Dict[str, Any])
async def get_scene_metadata(scene_id: str):
    scene = await CacheManager.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene.metadata.model_dump()

@router.get("/{scene_id}/benchmarks", response_model=Dict[str, Any])
async def get_scene_benchmarks(scene_id: str):
    scene = await CacheManager.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
    return scene.benchmarks.model_dump()

@router.delete("/{scene_id}")
async def delete_scene(scene_id: str):
    success = await CacheManager.delete_scene(scene_id)
    if not success:
        raise HTTPException(status_code=404, detail="Scene not found or could not be deleted")
    return {"status": "deleted"}
