import os
import time
import torch
import numpy as np
from PIL import Image
import cv2
from typing import Dict, Any
from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation

from app.core.interfaces import AIModuleInterface
from app.models.scene import Scene

class SegformerModule(AIModuleInterface):
    """
    Semantic segmentation for floors, walls, and ceilings using ADE20K Segformer.
    """
    def __init__(self):
        self.processor = None
        self.model = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._metrics = {"load_time": 0.0, "warmup_time": 0.0, "last_inference_time": 0.0}
        
    async def initialize(self) -> bool:
        return True
        
    async def load(self) -> bool:
        start_t = time.time()
        model_id = "nvidia/segformer-b0-finetuned-ade-512-512"
        self.processor = SegformerImageProcessor.from_pretrained(model_id)
        self.model = SegformerForSemanticSegmentation.from_pretrained(model_id)
        self.model.to(self.device)
        self.model.eval()
        self._metrics["load_time"] = time.time() - start_t
        return True
        
    async def warmup(self) -> bool:
        start_t = time.time()
        dummy_input = torch.zeros((1, 3, 512, 512), device=self.device)
        with torch.no_grad():
            self.model(dummy_input)
        self._metrics["warmup_time"] = time.time() - start_t
        return True
        
    async def validate(self, scene: Scene) -> bool:
        return True
        
    async def predict(self, scene: Scene, base_dir: str) -> Dict[str, Any]:
        start_t = time.time()
        
        intermediate_dir = os.path.join(base_dir, "analysis", "intermediate")
        os.makedirs(intermediate_dir, exist_ok=True)
        
        from app.services.storage import resolve_local_path
        path = resolve_local_path(scene.working_image_path)
        img = Image.open(path).convert("RGB")
        img.save(os.path.join(intermediate_dir, "segformer_preprocessed.png"))
        
        inputs = self.processor(images=img, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        self._metrics["last_inference_time"] = time.time() - start_t
        
        logits = outputs.logits
        import torch.nn.functional as F
        upsampled_logits = F.interpolate(
            logits,
            size=(img.height, img.width),
            mode="bilinear",
            align_corners=False
        )
        
        # Raw logits shape: (1, 150, H, W)
        pred_seg = upsampled_logits.argmax(dim=1)[0].cpu().numpy()
        np.save(os.path.join(intermediate_dir, "segformer_raw.npy"), pred_seg)
        
        # ADE20K mapping with confidence threshold
        from app.core.ai_config import ai_config
        conf_threshold = ai_config.segformer_confidence_threshold
        
        # Calculate max prob per pixel
        max_probs = F.softmax(upsampled_logits, dim=1)[0].max(dim=0).values.cpu().numpy()
        
        # Filter pred_seg by confidence
        confident_mask = max_probs >= conf_threshold
        pred_seg = pred_seg * confident_mask
        
        floor_mask = ((pred_seg == 3) & confident_mask).astype(np.uint8) * 255
        wall_mask = ((pred_seg == 0) & confident_mask).astype(np.uint8) * 255
        ceiling_mask = ((pred_seg == 5) & confident_mask).astype(np.uint8) * 255
        window_mask = ((pred_seg == 7) & confident_mask).astype(np.uint8) * 255
        door_mask = ((pred_seg == 14) & confident_mask).astype(np.uint8) * 255
        
        # Confidence map for floor (index 3)
        floor_probs = F.softmax(upsampled_logits, dim=1)[0, 3].cpu().numpy()
        cv2.imwrite(os.path.join(intermediate_dir, "segformer_floor_confidence.png"), (floor_probs * 255).astype(np.uint8))
        
        return {
            "segformer_masks": {
                "floor": floor_mask,
                "wall": wall_mask,
                "ceiling": ceiling_mask,
                "window": window_mask,
                "door": door_mask
            }
        }
        
    async def benchmark(self) -> Dict[str, float]:
        return self._metrics
        
    async def health_check(self) -> bool:
        return self.model is not None
        
    async def cleanup(self) -> None:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            
    async def shutdown(self) -> None:
        self.model = None
        self.processor = None
        await self.cleanup()
            
    def get_metadata(self) -> Dict[str, Any]:
        return {"name": "Segformer-B0-ADE20K", "version": "1.0", "device": str(self.device)}
