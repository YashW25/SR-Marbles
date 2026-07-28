from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any
from pydantic import BaseModel
import asyncio
import uuid

from app.services.cache_manager import CacheManager
from app.render.scheduler import RenderScheduler
from app.render.render_models import RenderConfiguration
from app.render.composite_models import CompositeConfiguration

router = APIRouter()
cache = CacheManager()
scheduler = RenderScheduler()

# Quick in-memory store for batch progress tracking (in production, use Redis)
BATCH_JOBS = {}

class BatchVariant(BaseModel):
    render_config: RenderConfiguration
    composite_config: CompositeConfiguration
    
class BatchRequest(BaseModel):
    variants: List[BatchVariant]

@router.post("/{scene_id}/batch")
async def batch_render(scene_id: str, request: BatchRequest, background_tasks: BackgroundTasks):
    """Submits multiple rendering variants to be processed asynchronously."""
    scene = await cache.get_scene(scene_id)
    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")
        
    job_id = str(uuid.uuid4())
    BATCH_JOBS[job_id] = {
        "status": "processing",
        "total": len(request.variants),
        "completed": 0,
        "results": []
    }
    
    background_tasks.add_task(_process_batch, scene_id, job_id, request.variants)
    
    return {"status": "success", "job_id": job_id}

@router.get("/batch/{job_id}")
async def get_batch_status(job_id: str):
    if job_id not in BATCH_JOBS:
        raise HTTPException(status_code=404, detail="Batch job not found")
    return BATCH_JOBS[job_id]

async def _process_batch(scene_id: str, job_id: str, variants: List[BatchVariant]):
    from app.services.project_manager import ProjectManager
    pm = ProjectManager()
    
    tasks = []
    # Create isolated projects for each variant so they don't overwrite the original scene
    for variant in variants:
        new_scene = await pm.duplicate_project(scene_id)
        if new_scene:
            # We schedule them one by one but in parallel.
            # Using asyncio.create_task allows parallel execution if engine isn't strictly blocking.
            task = scheduler.schedule_incremental_render(
                new_scene.id,
                variant.render_config,
                variant.composite_config,
                save_history=True
            )
            tasks.append((new_scene.id, task))
            
    # Wait for all tasks to complete
    for new_id, task in tasks:
        try:
            await task
            
            # Fetch the completed scene
            completed_scene = await cache.get_scene(new_id)
            BATCH_JOBS[job_id]["results"].append({
                "scene_id": new_id,
                "layer_image_path": completed_scene.composite_results.final_image_path
            })
        except Exception as e:
            BATCH_JOBS[job_id]["results"].append({
                "scene_id": new_id,
                "error": str(e)
            })
        finally:
            BATCH_JOBS[job_id]["completed"] += 1
            
    BATCH_JOBS[job_id]["status"] = "completed"
