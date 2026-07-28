import os
import time
import torch
import json
from PIL import Image
from typing import Dict, Any
from transformers import pipeline

from app.core.interfaces import AIModuleInterface
from app.models.scene import Scene

class ClassificationModule(AIModuleInterface):
    """
    Zero-shot scene classification using CLIP.
    """
    def __init__(self):
        self.classifier = None
        self.device = 0 if torch.cuda.is_available() else -1
        self.classes = [
            "bathroom", "kitchen", "bedroom", "living room", 
            "office", "hallway", "dining room", "store", "outdoor", "utility room"
        ]
        self._metrics = {"load_time": 0.0, "warmup_time": 0.0, "last_inference_time": 0.0}
        
    async def initialize(self) -> bool:
        return True
        
    async def load(self) -> bool:
        start_t = time.time()
        self.classifier = pipeline(
            "zero-shot-image-classification", 
            model="openai/clip-vit-base-patch32",
            device=self.device
        )
        self._metrics["load_time"] = time.time() - start_t
        return True
        
    async def warmup(self) -> bool:
        start_t = time.time()
        dummy_img = Image.new('RGB', (224, 224), color = 'white')
        self.classifier(dummy_img, candidate_labels=self.classes)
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
        
        results = self.classifier(img, candidate_labels=self.classes)
        self._metrics["last_inference_time"] = time.time() - start_t
        
        classification = {res["label"]: float(res["score"]) for res in results}
        
        # Save raw predictions
        with open(os.path.join(intermediate_dir, "clip_raw.json"), "w") as f:
            json.dump(classification, f)
            
        return {"scene_classification": classification}
        
    async def benchmark(self) -> Dict[str, float]:
        return self._metrics
        
    async def health_check(self) -> bool:
        return self.classifier is not None
        
    async def cleanup(self) -> None:
        pass
        
    async def shutdown(self) -> None:
        self.classifier = None
        
    def get_metadata(self) -> Dict[str, Any]:
        device = "cuda" if self.device == 0 else "cpu"
        return {"name": "CLIP-ViT-B/32", "version": "1.0", "device": device}
