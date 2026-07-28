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
    
    reports = []
    
    for img_name in images:
        print(f"\n--- Testing Regression for {img_name} ---")
        img_path = os.path.join(dummy_dir, img_name)
        
        with open(img_path, "rb") as f:
            file_bytes = f.read()
            
        scene = Scene()
        scene.original_image_path = img_path
        
        try:
            print("1. Running Image Pipeline (Validate, Meta, Preprocess)...")
            scene = await pipeline.process_new_upload(scene, file_bytes)
            
            print("2. Running AI Scene Analyzer (Model Manager)...")
            from app.services.cache_manager import CacheManager
            from app.core.config import settings
            base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene.id)
            
            start_t = time.time()
            analysis = await analyzer.analyze_scene(scene, base_dir)
            total_t = time.time() - start_t
            
            print(f"-> AI Engine Completed in {total_t:.2f}s")
            print(f"-> Intermediate outputs saved to: {os.path.join(base_dir, 'analysis')}")
            print(f"-> Classification: {list(analysis.classification.keys())[:3]}")
            print(f"-> Instances found: {len(analysis.instances)}")
            print(f"-> Walkable ratio: {analysis.walkable_area_ratio:.2f}")
            print(f"-> Scene Graph Nodes: {len(analysis.scene_graph.nodes)}")
            
            report = {
                "image": img_name,
                "scene_id": scene.id,
                "total_time": total_t,
                "benchmarks": scene.benchmarks.model_dump(),
                "instances_count": len(analysis.instances),
                "walkable_ratio": analysis.walkable_area_ratio
            }
            reports.append(report)
            
        except Exception as e:
            print(f"Error processing {img_name}: {e}")
            import traceback
            traceback.print_exc()

    # Save Regression Report
    report_path = os.path.join(os.path.dirname(__file__), 'regression_report.json')
    with open(report_path, "w") as f:
        json.dump(reports, f, indent=2)
    print(f"\nRegression report saved to {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
