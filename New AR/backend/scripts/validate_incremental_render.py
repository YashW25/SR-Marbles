import asyncio
import os
import sys
import json
import time

# Add backend to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.pipeline import PipelineManager
from app.models.scene import Scene
from app.ai.analyzer import SceneAnalyzer
from app.ai.geometry_engine import GeometryEngine
from app.ai.modules.depth_module import DepthModule
from app.render.render_models import RenderConfiguration, PatternType
from app.render.composite_models import CompositeConfiguration, MaterialProfile
from app.render.scheduler import RenderScheduler
from app.render.dependency_graph import DependencyGraphEngine

async def main():
    dummy_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'dummy images'))
    if not os.path.exists(dummy_dir):
        print(f"Directory not found: {dummy_dir}")
        return
        
    images = [f for f in os.listdir(dummy_dir) if f.endswith(('.jpg', '.jpeg', '.png'))]
    if not images:
        print("No images found.")
        return
        
    pipeline = PipelineManager()
    analyzer = SceneAnalyzer()
    geometry_engine = GeometryEngine()
    depth_module = DepthModule()
    
    scheduler = RenderScheduler()
    
    await depth_module.load()
    
    reports = []
    
    # 1. Base Config
    r_config_1 = RenderConfiguration(
        tile_width_mm=600.0,
        tile_height_mm=600.0,
        pattern_type=PatternType.RUNNING_BOND,
        grout_width_mm=5.0,
        grout_color=[50, 50, 50]
    )
    c_config_1 = CompositeConfiguration(
        material_profile=MaterialProfile.GLOSSY_CERAMIC,
        color_match_strength=0.8,
        shadow_intensity=1.0,
        reflection_intensity=1.2
    )
    
    # 2. Material Change (Fastest - Node 4 only)
    r_config_2 = r_config_1.model_copy()
    c_config_2 = c_config_1.model_copy()
    c_config_2.material_profile = MaterialProfile.MATT_CERAMIC
    
    # 3. Grout Change (Medium - Node 2,3,4)
    r_config_3 = r_config_2.model_copy()
    r_config_3.grout_color = [200, 200, 200]
    c_config_3 = c_config_2.model_copy()
    
    for img_name in images[:1]: # Test on just 1 image for speed
        print(f"\n--- Validating Incremental Render for {img_name} ---")
        img_path = os.path.join(dummy_dir, img_name)
        
        with open(img_path, "rb") as f:
            file_bytes = f.read()
            
        scene = Scene()
        scene.original_image_path = img_path
        
        # 0. AI setup
        scene = await pipeline.process_new_upload(scene, file_bytes)
        from app.services.cache_manager import CacheManager
        from app.core.config import settings
        base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene.id)
        
        await analyzer.analyze_scene(scene, base_dir)
        await depth_module.predict(scene, base_dir)
        scene.geometry = await geometry_engine.generate_geometry_package(scene, base_dir)
        
        # SAVE scene to DB so scheduler can read it
        cache = CacheManager()
        await cache.save_scene(scene)
        
        # Force lighting extraction first so we can measure render time purely
        from app.render.lighting_engine import LightingEngine
        LightingEngine().extract_maps(scene.working_image_path, scene.ai_results.get("floor_mask_path", ""), base_dir)
        
        # Test 1: Cold Start (Full Pipeline)
        t0 = time.time()
        await scheduler.schedule_incremental_render(scene.id, r_config_1, c_config_1)
        t_cold = time.time() - t0
        print(f"Cold Render Time: {t_cold*1000:.2f} ms")
        
        # Test 2: Material Change (Hot Start)
        t0 = time.time()
        await scheduler.schedule_incremental_render(scene.id, r_config_2, c_config_2)
        t_hot = time.time() - t0
        print(f"Hot Render Time (Material Only): {t_hot*1000:.2f} ms")
        
        # Test 3: Pattern Change (Warm Start)
        t0 = time.time()
        await scheduler.schedule_incremental_render(scene.id, r_config_3, c_config_3)
        t_warm = time.time() - t0
        print(f"Warm Render Time (Pattern -> Composite): {t_warm*1000:.2f} ms")
        
        # Test 4: Undo
        scene = await scheduler.cache_manager.get_scene(scene.id)
        print(f"History Index before Undo: {scene.current_history_index}")
        # Manual undo trigger logic
        scene.current_history_index -= 1
        node = scene.history[scene.current_history_index]
        t0 = time.time()
        await scheduler.schedule_incremental_render(scene.id, RenderConfiguration(**node["render_config"]), CompositeConfiguration(**node["composite_config"]), save_history=False)
        t_undo = time.time() - t0
        print(f"Undo Render Time (Should be Hot since it's just composite change from previous): {t_undo*1000:.2f} ms")
        
        assert t_hot < t_cold, "Hot render should be faster than cold render"
        assert t_hot < t_warm, "Hot render should be faster than warm render"

    await depth_module.shutdown()
    print("\nIncremental Validation Successful!")

if __name__ == "__main__":
    asyncio.run(main())
