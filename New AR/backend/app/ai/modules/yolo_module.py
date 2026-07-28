import os
import time
import torch
import numpy as np
from PIL import Image
import cv2
from typing import Dict, Any
from ultralytics import YOLO
import uuid

from app.core.interfaces import AIModuleInterface
from app.models.scene import Scene
from app.ai.models import ObjectInstance, BoundingBox, Point

class YoloModule(AIModuleInterface):
    """
    Instance segmentation for objects/furniture using YOLO11n-seg.
    """
    def __init__(self):
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._metrics = {"load_time": 0.0, "warmup_time": 0.0, "last_inference_time": 0.0}
        
    async def initialize(self) -> bool:
        return True
        
    async def load(self) -> bool:
        start_t = time.time()
        self.model = YOLO('yolo11n-seg.pt')
        self._metrics["load_time"] = time.time() - start_t
        return True
        
    async def warmup(self) -> bool:
        start_t = time.time()
        dummy_input = torch.zeros((1, 3, 640, 640), device=self.device)
        self.model(dummy_input, verbose=False)
        self._metrics["warmup_time"] = time.time() - start_t
        return True
        
    async def validate(self, scene: Scene) -> bool:
        return True
        
    async def predict(self, scene: Scene, base_dir: str) -> Dict[str, Any]:
        start_t = time.time()
        
        # Intermediate Outputs tracking
        intermediate_dir = os.path.join(base_dir, "analysis", "intermediate")
        os.makedirs(intermediate_dir, exist_ok=True)
        
        from app.services.storage import resolve_local_path
        path = resolve_local_path(scene.working_image_path)
        img = Image.open(path).convert("RGB")
        img.save(os.path.join(intermediate_dir, "yolo_preprocessed.png"))
        
        # Inference
        from app.core.ai_config import ai_config
        results = self.model(
            img, 
            retina_masks=True, 
            verbose=False, 
            conf=ai_config.yolo_confidence_threshold,
            iou=ai_config.yolo_nms_threshold
        )
        self._metrics["last_inference_time"] = time.time() - start_t
        
        raw_result = results[0]
        
        # Extract instances
        instances = []
        if raw_result.masks is not None:
            boxes = raw_result.boxes
            masks = raw_result.masks.data.cpu().numpy()
            
            # Confidence map (just average masks weighted by confidence)
            conf_map = np.zeros((masks.shape[1], masks.shape[2]), dtype=np.float32)
            
            from app.core.ai_config import ai_config
            
            for i in range(len(boxes)):
                conf = float(boxes.conf[i])
                if conf < ai_config.yolo_confidence_threshold:
                    continue
                    
                cls_id = int(boxes.cls[i])
                label = self.model.names[cls_id]
                
                xyxy = boxes.xyxy[i].cpu().numpy()
                bbox = BoundingBox(
                    x_min=float(xyxy[0]), y_min=float(xyxy[1]),
                    x_max=float(xyxy[2]), y_max=float(xyxy[3])
                )
                
                polygon = []
                if raw_result.masks.xy is not None and len(raw_result.masks.xy) > i:
                    segment = raw_result.masks.xy[i]
                    polygon = [Point(x=float(pt[0]), y=float(pt[1])) for pt in segment]
                
                mask_np = masks[i]
                conf_map += mask_np * conf
                area = float(np.sum(mask_np > 0))
                
                inst = ObjectInstance(
                    id=str(uuid.uuid4()),
                    label=label,
                    confidence=conf,
                    area=area,
                    bbox=bbox,
                    polygon=polygon
                )
                instances.append({"instance": inst, "mask": mask_np})
            
            # Normalize confidence map and save
            if conf_map.max() > 0:
                conf_map = conf_map / conf_map.max()
            cv2.imwrite(os.path.join(intermediate_dir, "yolo_confidence_map.png"), (conf_map * 255).astype(np.uint8))
                
        return {"yolo_instances": instances}
        
    async def benchmark(self) -> Dict[str, float]:
        return self._metrics
        
    async def health_check(self) -> bool:
        return self.model is not None
        
    async def cleanup(self) -> None:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            
    async def shutdown(self) -> None:
        self.model = None
        await self.cleanup()
            
    def get_metadata(self) -> Dict[str, Any]:
        return {"name": "YOLO11n-seg", "version": "11.0", "device": self.device}
