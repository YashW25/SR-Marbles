import asyncio
import os
import sys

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
    
    for img_name in images:
        print(f"\n--- Processing {img_name} ---")
        img_path = os.path.join(dummy_dir, img_name)
        
        with open(img_path, "rb") as f:
            file_bytes = f.read()
            
        scene = Scene()
        scene.original_image_path = img_path
        
        try:
            print("Running initial pipeline (validate, metadata, preprocess)...")
            scene = await pipeline.process_new_upload(scene, file_bytes)
            
            print("Running AI Analyzer...")
            from app.services.cache_manager import CacheManager
            from app.core.config import settings
            base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene.id)
            
            analysis = await analyzer.analyze_scene(scene, base_dir)
            
            print("Analysis Complete!")
            print(f"Classification: {list(analysis.classification.keys())[:3]}")
            print(f"Instances found: {len(analysis.instances)}")
            print(f"Walkable ratio: {analysis.walkable_area_ratio:.2f}")
            print(f"Scene Graph Nodes: {len(analysis.scene_graph.nodes)}")
            
        except Exception as e:
            print(f"Error processing {img_name}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
