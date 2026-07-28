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
    
    await depth_module.load()
    
    reports = []
    
    for img_name in images:
        print(f"\n--- Validating Geometry for {img_name} ---")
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
            
            # 2. Depth Inference
            print("-> Running Depth Inference...")
            depth_result = await depth_module.predict(scene, base_dir)
            
            # 3. Geometry Generation
            print("-> Generating Geometry Package...")
            geometry = await geometry_engine.generate_geometry_package(scene, base_dir)
            
            report = {
                "image": img_name,
                "depth": {
                    "mean": geometry.depth.mean_depth,
                    "min": geometry.depth.min_depth,
                    "max": geometry.depth.max_depth
                },
                "plane": {
                    "normal": [geometry.floor_plane.normal_x, geometry.floor_plane.normal_y, geometry.floor_plane.normal_z],
                    "confidence": geometry.floor_plane.confidence
                },
                "camera": {
                    "pitch": geometry.camera_pose.pitch_degrees,
                    "roll": geometry.camera_pose.roll_degrees
                },
                "vanishing_points": {
                    "vp1": geometry.vanishing_points.vp1.model_dump() if geometry.vanishing_points.vp1 else None,
                    "confidence": geometry.vanishing_points.confidence
                },
                "homography": {
                    "has_matrix": geometry.homography.matrix is not None,
                    "confidence": geometry.homography.confidence
                },
                "polygon": {
                    "vertices": len(geometry.placement_polygon.vertices),
                    "safe_area": geometry.placement_polygon.safe_area
                },
                "metadata": geometry.metadata
            }
            reports.append(report)
            print("-> Success!")
            
        except Exception as e:
            print(f"Error processing {img_name}: {e}")
            import traceback
            traceback.print_exc()

    await depth_module.shutdown()

    # Save Validation Report
    report_path = os.path.join(os.path.dirname(__file__), 'geometry_validation_report.json')
    with open(report_path, "w") as f:
        json.dump(reports, f, indent=2)
    print(f"\nGeometry Validation report saved to {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
