import numpy as np
import cv2
import logging

logger = logging.getLogger(__name__)

class Stage6Occlusion:
    def __init__(self):
        logger.info("Initializing Stage 6 Occlusion Handler")
        
    def generate_occlusion_masks(self, semantic_results: dict, instance_results: dict) -> dict:
        """
        Combines semantic masks and instance masks to determine occlusions.
        """
        logger.info("Running Stage 6 Occlusion Mask Generation")
        
        # 1. Semantic Obstacles (from Stage 2)
        semantic_obstacle_mask = semantic_results.get("obstacle_mask", np.zeros((100, 100), dtype=np.uint8))
        
        # 2. Instance Obstacles (from Stage 3)
        # Combine all instance masks that are likely to be obstacles
        h, w = semantic_obstacle_mask.shape
        instance_obstacle_mask = np.zeros((h, w), dtype=np.uint8)
        
        obstacle_classes = ['person', 'chair', 'couch', 'bed', 'dining table', 'potted plant', 'tv', 'laptop', 'mouse', 'remote', 'keyboard', 'cell phone']
        
        for inst in instance_results.get("instances", []):
            if inst["class_name"] in obstacle_classes and inst["confidence"] > 0.5:
                # Resize instance mask if necessary
                inst_mask = inst["mask"]
                if inst_mask.shape != (h, w):
                    inst_mask = cv2.resize(inst_mask, (w, h), interpolation=cv2.INTER_NEAREST)
                instance_obstacle_mask = cv2.bitwise_or(instance_obstacle_mask, inst_mask)
                
        # 3. Combine Semantic and Instance
        final_obstacle_mask = cv2.bitwise_or(semantic_obstacle_mask, instance_obstacle_mask)
        
        # 4. Shadows and Reflections (Placeholder for advanced detection)
        # A more advanced approach uses image intensity and depth discontinuities
        shadow_mask = np.zeros((h, w), dtype=np.uint8)
        reflection_mask = np.zeros((h, w), dtype=np.uint8)
        
        return {
            "final_obstacle_mask": final_obstacle_mask,
            "shadow_mask": shadow_mask,
            "reflection_mask": reflection_mask
        }
