import logging
import numpy as np
import cv2
from typing import List, Dict, Any
from app.vision.edge_refiner import EdgeRefiner

logger = logging.getLogger(__name__)

class ObjectDetector:
    """
    Production-ready Object Detector and Occlusion boundary refiner.
    Takes rough neural network instance segmentations and outputs subpixel-accurate occlusion masks.
    """
    def __init__(self):
        # List of classes that should definitely block/occlude the floor tiles to prevent bleed
        self.blocking_classes = {
            "chair", "couch", "bed", "dining table", "table", "bench", 
            "potted plant", "refrigerator", "sink", "toilet", "tv", 
            "laptop", "person", "dog", "cat", "oven", "microwave",
            "box", "bag", "shoes", "construction material"
        }

    def generate_occlusion_mask(self, original_image_path: str, yolo_instances: List[Dict[str, Any]], height: int, width: int) -> np.ndarray:
        """
        Processes YOLO instance segmentations, refines their boundaries with Guided Filter, 
        and merges them into a high-resolution binary occlusion mask.
        """
        logger.info(f"Generating occlusion mask from {len(yolo_instances)} instances.")
        occlusion_mask = np.zeros((height, width), dtype=np.uint8)
        
        # Load guide image for Guided Filtering
        guide_img = cv2.imread(original_image_path)
        if guide_img is None:
            logger.warning("No guide image found for occlusion edge refinement. Falling back to rough masks.")
            
        for item in yolo_instances:
            inst = item["instance"]
            mask = item["mask"]
            
            # Check if this object should block tiles
            if inst.label in self.blocking_classes or inst.is_occluder:
                # Resize mask to target dimensions if needed
                if mask.shape[:2] != (height, width):
                    mask_resized = cv2.resize((mask * 255).astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST)
                else:
                    mask_resized = (mask * 255).astype(np.uint8)
                    
                # Refine the boundary using the guided filter
                if guide_img is not None:
                    refined_mask = EdgeRefiner.guided_filter(guide_img, mask_resized, r=8, eps=1e-3)
                else:
                    refined_mask = mask_resized
                    
                # Combine using bitwise OR
                occlusion_mask = cv2.bitwise_or(occlusion_mask, refined_mask)
                
        # Apply a minor threshold to binary mask after guided filtering
        _, binary_occlusion = cv2.threshold(occlusion_mask, 127, 255, cv2.THRESH_BINARY)
        return binary_occlusion
