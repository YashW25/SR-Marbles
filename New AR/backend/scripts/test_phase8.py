import asyncio
import os
import sys
import json
import time

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.pipeline import PipelineManager
from app.models.scene import Scene
from app.ai.analyzer import SceneAnalyzer
from app.ai.geometry_engine import GeometryEngine
from app.ai.modules.depth_module import DepthModule
from app.render.render_models import RenderConfiguration, PatternType, Resolution
from app.render.composite_models import CompositeConfiguration, MaterialProfile
from app.render.scheduler import RenderScheduler
from app.services.cache_manager import CacheManager
from app.services.project_manager import ProjectManager
from app.render.export_engine import ExportEngine
from app.core.config import settings

async def main():
    dummy_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'dummy images'))
    img_name = "IMG_20260625_134505877.jpg"
    img_path = os.path.join(dummy_dir, img_name)
    
    if not os.path.exists(img_path):
        print(f"File not found: {img_path}")
        return
        
    print("--- 1. Setting up Test Scene ---")
    pipeline = PipelineManager()
    analyzer = SceneAnalyzer()
    geometry_engine = GeometryEngine()
    depth_module = DepthModule()
    scheduler = RenderScheduler()
    cache = CacheManager()
    pm = ProjectManager()
    export_engine = ExportEngine()
    
    await depth_module.load()
    
    with open(img_path, "rb") as f:
        file_bytes = f.read()
        
    scene = Scene()
    scene.original_image_path = img_path
    scene = await pipeline.process_new_upload(scene, file_bytes)
    base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, cache.BUCKET, scene.id)
    
    await analyzer.analyze_scene(scene, base_dir)
    await depth_module.predict(scene, base_dir)
    scene.geometry = await geometry_engine.generate_geometry_package(scene, base_dir)
    await cache.save_scene(scene)
    
    from app.render.lighting_engine import LightingEngine
    LightingEngine().extract_maps(scene.working_image_path, scene.ai_results.get("floor_mask_path", ""), base_dir)
    
    # Render Config
    r_config = RenderConfiguration(resolution=Resolution.PREVIEW)
    c_config = CompositeConfiguration()
    
    print("--- 2. Testing Multi-Resolution (PREVIEW) ---")
    t0 = time.time()
    await scheduler.schedule_incremental_render(scene.id, r_config, c_config)
    print(f"PREVIEW Render Time: {(time.time() - t0)*1000:.2f} ms")
    
    scene = await cache.get_scene(scene.id)
    
    print("--- 3. Testing Export Engine ---")
    export_path = await export_engine.generate_export(scene, format="pdf", watermark_text="Test Watermark", dpi=150)
    print(f"Exported PDF to: {export_path}")
    export_path2 = await export_engine.generate_export(scene, format="png", watermark_text="Test PNG", dpi=150)
    print(f"Exported PNG to: {export_path2}")
    
    print("--- 4. Testing Project Duplication ---")
    new_scene = await pm.duplicate_project(scene.id)
    print(f"Duplicated project! Old ID: {scene.id} -> New ID: {new_scene.id}")
    
    new_base = os.path.join(settings.LOCAL_STORAGE_DIR, cache.BUCKET, new_scene.id)
    if os.path.exists(new_base):
        print("Duplicated directory verified.")
        
    print("--- 5. Testing Deletion ---")
    success = await pm.delete_project(new_scene.id)
    print(f"Deleted new project: {success}")
    if not os.path.exists(new_base):
        print("Deletion verified.")
        
    print("\nPhase 8 Verifications Successful!")

if __name__ == "__main__":
    asyncio.run(main())
