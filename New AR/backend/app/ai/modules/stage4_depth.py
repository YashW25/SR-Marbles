import torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
from PIL import Image
import numpy as np
import logging

logger = logging.getLogger(__name__)

class Stage4DepthEstimation:
    def __init__(self, model_id="depth-anything/Depth-Anything-V2-Small-hf"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Stage 4 Depth Model ({model_id}) on {self.device}...")
        self.processor = AutoImageProcessor.from_pretrained(model_id)
        self.model = AutoModelForDepthEstimation.from_pretrained(model_id).to(self.device)
        self.model.eval()
        
    def estimate_depth(self, image: Image.Image) -> dict:
        """Estimates dense depth map from an image."""
        logger.info("Running Stage 4 Depth Estimation")
        
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        predicted_depth = outputs.predicted_depth
        
        # Interpolate to original size
        prediction = torch.nn.functional.interpolate(
            predicted_depth.unsqueeze(1),
            size=(image.height, image.width),
            mode="bicubic",
            align_corners=False,
        ).squeeze()
        
        depth_map = prediction.cpu().numpy()
        
        # Normalize depth map to 0-255 for visualization/saving
        depth_min = depth_map.min()
        depth_max = depth_map.max()
        depth_normalized = (depth_map - depth_min) / (depth_max - depth_min + 1e-8)
        depth_normalized = (depth_normalized * 255.0).astype(np.uint8)
        
        return {
            "depth_map_raw": depth_map,
            "depth_map_normalized": depth_normalized,
            "min_depth": float(depth_min),
            "max_depth": float(depth_max),
            "mean_depth": float(np.mean(depth_map))
        }
