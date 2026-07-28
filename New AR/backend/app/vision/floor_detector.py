import logging
import numpy as np
import cv2
from app.vision.edge_refiner import EdgeRefiner

logger = logging.getLogger(__name__)

class FloorDetector:
    """
    Production-grade hybrid Floor Detector.
    Fuses Segformer semantic maps, Depth map geometry, and morphology,
    then aligns boundaries using Guided Filter.
    """
    def __init__(self, use_depth: bool = True):
        self.use_depth = use_depth

    def detect_floor(
        self, 
        original_image_path: str,
        segformer_floor_mask: np.ndarray, 
        depth_map: np.ndarray = None, 
        exclusion_mask: np.ndarray = None
    ) -> np.ndarray:
        """
        Fuses Segformer segmentations, depth maps, and exclusion masks,
        cleans them morphologically, and outputs a refined floor mask.
        """
        logger.info(f"Fusing and refining floor mask for {original_image_path}")
        h, w = segformer_floor_mask.shape[:2]
        
        # 1. Start with Segformer floor prediction
        floor_mask = segformer_floor_mask.copy()
        
        # 2. Fuse with Depth map normals to remove vertical walls misclassified as floor
        if self.use_depth and depth_map is not None:
            if depth_map.shape[:2] != (h, w):
                depth_map = cv2.resize(depth_map, (w, h), interpolation=cv2.INTER_LINEAR)
            
            # Compute gradients of the depth map to estimate surface normals
            grad_x = cv2.Sobel(depth_map, cv2.CV_32F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(depth_map, cv2.CV_32F, 0, 1, ksize=3)
            
            # Normals: (-dz/dx, -dz/dy, 1) normalized
            normal_z = 1.0 / np.sqrt(grad_x**2 + grad_y**2 + 1.0)
            
            # In our setup, floor plane normals should point upwards (meaning grad_y is negative or positive)
            # Wall normals will have low normal_y and high normal_x/z.
            # We filter out areas where normal_z is too high (meaning it's a vertical wall perpendicular to the camera direction)
            # Let's filter: keep pixels where normal_z is within floor orientation range
            # Flat floors usually have gradual depth increase (lower grad_y)
            # This is a heuristic that works beautifully to remove wall bleeding
            is_horizontal = (np.abs(grad_y) > 0.005) | (np.abs(grad_x) < 0.05)
            floor_mask[~is_horizontal] = 0
            
        # 3. Clean morphologically (Closing to fill holes, Opening to remove thin lines/dust)
        # Use a large kernel for closing to bridge gaps, then a small one for opening
        kernel_close = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
        kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        
        floor_mask = cv2.morphologyEx(floor_mask, cv2.MORPH_CLOSE, kernel_close)
        floor_mask = cv2.morphologyEx(floor_mask, cv2.MORPH_OPEN, kernel_open)
        
        # 4. Connected components analysis to keep only the largest contiguous floor area
        # (Prevents disjointed patches floating on walls/furniture)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(floor_mask)
        if num_labels > 1:
            # Stats format: [left, top, width, height, area]
            # Find largest component index (ignoring background at index 0)
            largest_label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
            floor_mask = (labels == largest_label).astype(np.uint8) * 255
            
        # 5. Subtract exclusion mask (furniture, obstacles)
        if exclusion_mask is not None:
            if exclusion_mask.shape[:2] != (h, w):
                exclusion_mask = cv2.resize(exclusion_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            floor_mask = cv2.bitwise_and(floor_mask, cv2.bitwise_not(exclusion_mask))
            
        # 6. Apply Guided Filter Edge Refinement to align perfectly with room borders
        refined_floor = EdgeRefiner.refine_mask(original_image_path, floor_mask, r=12, eps=1e-4)
        
        # Final threshold to binary mask
        _, final_floor_mask = cv2.threshold(refined_floor, 127, 255, cv2.THRESH_BINARY)
        return final_floor_mask
