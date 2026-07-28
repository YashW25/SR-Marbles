import torch
import numpy as np
from PIL import Image
from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
import logging

logger = logging.getLogger(__name__)

class Stage2SemanticSegmentation:
    def __init__(self, model_id="facebook/mask2former-swin-tiny-ade-semantic"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading Stage 2 Semantic Seg Model ({model_id}) on {self.device}...")
        self.processor = AutoImageProcessor.from_pretrained(model_id)
        self.model = Mask2FormerForUniversalSegmentation.from_pretrained(model_id).to(self.device)
        self.model.eval()
        
    def segment_scene(self, image: Image.Image) -> dict:
        """Generates semantic segmentation masks."""
        logger.info("Running Stage 2 Semantic Segmentation")
        
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            
        # Target size for the predicted mask
        target_size = [image.height, image.width]
        
        # Post-process to get semantic segmentation map
        predicted_semantic_map = self.processor.post_process_semantic_segmentation(
            outputs, target_sizes=[target_size]
        )[0]
        
        semantic_map = predicted_semantic_map.cpu().numpy()
        
        # ADE20K Labels Mapping (Partial, focused on our classes)
        # ADE20K class 4 = floor, 1 = wall, 6 = ceiling, 8 = bed, 16 = rug, 20 = chair, 32 = cabinet, 34 = table, 12 = person
        # Note: ADE20K labels can vary slightly depending on the exact dataset version, we extract what's common.
        
        floor_mask = (semantic_map == 4).astype(np.uint8) * 255
        wall_mask = (semantic_map == 1).astype(np.uint8) * 255
        ceiling_mask = (semantic_map == 6).astype(np.uint8) * 255
        
        # Furniture/Obstacles (combine typical object classes)
        obstacle_classes = [8, 12, 16, 20, 32, 34, 43, 44] # bed, person, rug, chair, cabinet, table, sofa, monitor, etc
        obstacle_mask = np.isin(semantic_map, obstacle_classes).astype(np.uint8) * 255
        
        return {
            "floor_mask": floor_mask,
            "wall_mask": wall_mask,
            "ceiling_mask": ceiling_mask,
            "obstacle_mask": obstacle_mask,
            "semantic_map": semantic_map
        }
