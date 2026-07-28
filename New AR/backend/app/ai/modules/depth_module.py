import os
import time
import torch
import numpy as np
from PIL import Image
import cv2
from typing import Dict, Any
from transformers import pipeline

from app.core.interfaces import AIModuleInterface
from app.services.storage import to_static_url
from app.models.scene import Scene
from app.ai.geometry_models import DepthData

class DepthModule(AIModuleInterface):
    """
    Monocular Depth Estimation using Depth Anything V2.
    """
    def __init__(self):
        self.pipe = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._metrics = {"load_time": 0.0, "warmup_time": 0.0, "last_inference_time": 0.0}
        
    async def initialize(self) -> bool:
        return True
        
    async def load(self) -> bool:
        start_t = time.time()
        # "depth-anything/Depth-Anything-V2-Small-hf" is standard HuggingFace depth pipeline
        self.pipe = pipeline(task="depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device=0 if self.device == "cuda" else -1)
        self._metrics["load_time"] = time.time() - start_t
        return True
        
    async def warmup(self) -> bool:
        start_t = time.time()
        # Warmup with dummy image
        dummy_img = Image.new("RGB", (518, 518), color="black")
        self.pipe(dummy_img)
        self._metrics["warmup_time"] = time.time() - start_t
        return True
        
    async def validate(self, scene: Scene) -> bool:
        return True
        
    async def predict(self, scene: Scene, base_dir: str) -> Dict[str, Any]:
        start_t = time.time()
        
        intermediate_dir = os.path.join(base_dir, "analysis", "geometry")
        os.makedirs(intermediate_dir, exist_ok=True)
        
        from app.services.storage import resolve_local_path
        path = resolve_local_path(scene.working_image_path)
        img = Image.open(path).convert("RGB")
        
        # Inference
        result = self.pipe(img)
        self._metrics["last_inference_time"] = time.time() - start_t
        
        depth_img = result["depth"]
        depth_map = np.array(depth_img).astype(np.float32)
        
        # Invert depth if Depth Anything V2 outputs disparity/inverse depth (higher = closer). 
        # Usually depth map 255 = closest, 0 = furthest for depth anything.
        # We need physical depth where lower = closer, higher = furthest (pseudo-metric).
        # We'll normalize to 0-1 where 0 is closest.
        if depth_map.max() > depth_map.min():
            # Depth Anything V2: larger value = closer
            depth_map = depth_map.max() - depth_map
            depth_map = depth_map / (depth_map.max() - depth_map.min() + 1e-6)
        
        # Resize to original image size if it changed
        if depth_map.shape[:2] != (img.height, img.width):
            depth_map = cv2.resize(depth_map, (img.width, img.height), interpolation=cv2.INTER_LINEAR)
            
        # Save absolute depth map as raw numpy
        raw_path = os.path.join(intermediate_dir, "raw_depth.npy")
        np.save(raw_path, depth_map)
        
        # Save visual heatmap
        heatmap = cv2.applyColorMap((depth_map * 255).astype(np.uint8), cv2.COLORMAP_JET)
        heatmap_path = os.path.join(intermediate_dir, "depth_heatmap.png")
        cv2.imwrite(heatmap_path, heatmap)
        
        # Confidence map (Placeholder: assumption that extreme edges/values might be less confident)
        # For now, base it on variance filter
        confidence = np.ones_like(depth_map)
        conf_path = os.path.join(intermediate_dir, "depth_confidence.npy")
        np.save(conf_path, confidence)
        
        scene.geometry.depth = DepthData(
            depth_map_path=to_static_url(raw_path),
            confidence_map_path=to_static_url(conf_path),
            min_depth=float(depth_map.min()),
            max_depth=float(depth_map.max()),
            mean_depth=float(depth_map.mean())
        )
        
        return {"depth_map": depth_map}
        
    async def benchmark(self) -> Dict[str, float]:
        return self._metrics
        
    async def health_check(self) -> bool:
        return self.pipe is not None
        
    async def cleanup(self) -> None:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            
    async def shutdown(self) -> None:
        self.pipe = None
        await self.cleanup()
            
    def get_metadata(self) -> Dict[str, Any]:
        return {"name": "Depth-Anything-V2-Small", "version": "v2", "device": self.device}
