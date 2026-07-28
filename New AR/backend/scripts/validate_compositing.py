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
from app.render.renderer import Renderer
from app.render.render_models import RenderConfiguration, PatternType
from app.render.compositor import Compositor
from app.render.composite_models import CompositeConfiguration, MaterialProfile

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
    renderer = Renderer()
    compositor = Compositor()
    
    await depth_module.load()
    
    reports = []
    
    render_config = RenderConfiguration(
        tile_width_mm=600.0,
        tile_height_mm=600.0,
        pattern_type=PatternType.RUNNING_BOND,
        grout_width_mm=5.0,
        grout_color=[50, 50, 50]
    )
    
    composite_config = CompositeConfiguration(
        material_profile=MaterialProfile.GLOSSY_CERAMIC,
        color_match_strength=0.8,
        shadow_intensity=1.0,
        reflection_intensity=1.2
    )
    
    for img_name in images:
        print(f"\n--- Validating Compositing for {img_name} ---")
        img_path = os.path.join(dummy_dir, img_name)
        
        with open(img_path, "rb") as f:
            file_bytes = f.read()
            
        scene = Scene()
        scene.original_image_path = img_path
        
        try:
            # 1. Pipeline & Analysis
            scene = await pipeline.process_new_upload(scene, file_bytes)
            from app.services.cache_manager import CacheManager
            from app.core.config import settings
            base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene.id)
            
            await analyzer.analyze_scene(scene, base_dir)
            
            # 2. Geometry
            await depth_module.predict(scene, base_dir)
            geometry = await geometry_engine.generate_geometry_package(scene, base_dir)
            scene.geometry = geometry
            
            # 3. Render
            print("-> Running Raw Render...")
            render_layer = await renderer.render_scene(scene, render_config, base_dir)
            scene.render_results = render_layer
            
            # 4. Composite
            print("-> Running Photorealistic Compositor...")
            composite_layer = await compositor.generate_photorealistic_render(scene, composite_config, base_dir)
            
            report = {
                "image": img_name,
                "composite_config": composite_config.model_dump(),
                "metadata": composite_layer.metadata.model_dump(),
                "paths": {
                    "final": composite_layer.final_image_path,
                    "lighting": composite_layer.lighting_map_path,
                    "shadow": composite_layer.shadow_map_path,
                    "reflection": composite_layer.reflection_map_path
                }
            }
            reports.append(report)
            print("-> Success!")
            
        except Exception as e:
            print(f"Error processing {img_name}: {e}")
            import traceback
            traceback.print_exc()

    await depth_module.shutdown()

    # Save Validation Report
    report_path = os.path.join(os.path.dirname(__file__), 'composite_validation_report.json')
    with open(report_path, "w") as f:
        json.dump(reports, f, indent=2)
    print(f"\nCompositing Validation report saved to {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
