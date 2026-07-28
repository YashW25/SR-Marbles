import asyncio
import os
import sys
import json
import time
import numpy as np

# Add backend to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.core.pipeline import PipelineManager
from app.models.scene import Scene
from app.ai.analyzer import SceneAnalyzer

async def validate_image(img_name, img_path, pipeline, analyzer, env_name):
    # Set the environment variable to switch config
    os.environ["ENVIRONMENT"] = env_name
    from app.core.ai_config import get_ai_config
    ai_config = get_ai_config(env_name)
    
    print(f"\n--- Validating {img_name} in {env_name.upper()} Profile ---")
    
    with open(img_path, "rb") as f:
        file_bytes = f.read()
        
    scene = Scene()
    scene.original_image_path = img_path
    
    try:
        scene = await pipeline.process_new_upload(scene, file_bytes)
        
        from app.services.cache_manager import CacheManager
        from app.core.config import settings
        base_dir = os.path.join(settings.LOCAL_STORAGE_DIR, CacheManager.BUCKET, scene.id)
        
        start_t = time.time()
        analysis = await analyzer.analyze_scene(scene, base_dir)
        total_t = time.time() - start_t
        
        # Calculate Confidence Statistics
        confidences = [inst.confidence for inst in analysis.instances]
        avg_conf = float(np.mean(confidences)) if confidences else 0.0
        min_conf = float(np.min(confidences)) if confidences else 0.0
        max_conf = float(np.max(confidences)) if confidences else 0.0
        
        # Validate Intermediate Outputs
        intermediate_dir = os.path.join(base_dir, "analysis", "intermediate")
        expected_outputs = [
            "yolo_preprocessed.png", 
            "segformer_preprocessed.png", 
            "final_overlay.png"
        ]
        missing_outputs = []
        for out in expected_outputs:
            if not os.path.exists(os.path.join(intermediate_dir, out)):
                missing_outputs.append(out)
                
        # Simulate Error Injection (Corrupted image path)
        error_handled = False
        try:
            bad_scene = Scene()
            bad_scene.original_image_path = "non_existent_file.jpg"
            bad_scene.working_image_path = "non_existent_file.jpg"
            await analyzer.analyze_scene(bad_scene, base_dir)
        except Exception as e:
            error_handled = True
            print(f"-> Error injection successfully caught: {e}")
            
        report = {
            "image": img_name,
            "profile": env_name,
            "scene_id": scene.id,
            "total_time": total_t,
            "benchmarks": scene.benchmarks.model_dump(),
            "metrics": {
                "instances_count": len(analysis.instances),
                "walkable_ratio": analysis.walkable_area_ratio,
                "confidence_avg": avg_conf,
                "confidence_min": min_conf,
                "confidence_max": max_conf,
            },
            "validation": {
                "missing_intermediate_outputs": missing_outputs,
                "error_injection_handled": error_handled,
                "blur_threshold_used": ai_config.blur_threshold,
                "confidence_threshold_used": ai_config.yolo_confidence_threshold
            }
        }
        return report
        
    except Exception as e:
        print(f"Error processing {img_name}: {e}")
        import traceback
        traceback.print_exc()
        return None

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
        img_path = os.path.join(dummy_dir, img_name)
        
        # Test Development Profile
        dev_report = await validate_image(img_name, img_path, pipeline, analyzer, "development")
        if dev_report: reports.append(dev_report)
        
        # Test Production Profile
        prod_report = await validate_image(img_name, img_path, pipeline, analyzer, "production")
        if prod_report: reports.append(prod_report)

    # Save Validation Report
    report_path = os.path.join(os.path.dirname(__file__), 'ai_validation_report.json')
    with open(report_path, "w") as f:
        json.dump(reports, f, indent=2)
    print(f"\nAI Validation report saved to {report_path}")

if __name__ == "__main__":
    asyncio.run(main())
