import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class EdgeRefiner:
    """
    Subpixel Edge Refiner using an optimized Guided Filter.
    Aligns rough neural network segmentation boundaries to high-resolution visual edges.
    """
    @staticmethod
    def guided_filter(guide: np.ndarray, src: np.ndarray, r: int = 8, eps: float = 1e-3) -> np.ndarray:
        """
        Fast Guided Filter implementation using OpenCV boxFilter.
        guide: Guidance image (original grayscale or color image, normalized to 0.0 - 1.0)
        src: Source image (rough mask, normalized to 0.0 - 1.0)
        r: Local window radius
        eps: Regularization parameter
        """
        # Ensure input shapes match
        h, w = src.shape[:2]
        if guide.shape[:2] != (h, w):
            guide = cv2.resize(guide, (w, h), interpolation=cv2.INTER_LINEAR)
            
        # Convert inputs to float32
        src_f = src.astype(np.float32)
        if len(guide.shape) == 3:
            guide_f = cv2.cvtColor(guide, cv2.COLOR_BGR2GRAY).astype(np.float32)
        else:
            guide_f = guide.astype(np.float32)
            
        # Normalize guide and src if they are not already
        if guide_f.max() > 1.0:
            guide_f = guide_f / 255.0
        if src_f.max() > 1.0:
            src_f = src_f / 255.0

        # Guided filter steps using cv2.boxFilter
        mean_I = cv2.boxFilter(guide_f, -1, (r, r))
        mean_p = cv2.boxFilter(src_f, -1, (r, r))
        mean_Ip = cv2.boxFilter(guide_f * src_f, -1, (r, r))
        
        cov_Ip = mean_Ip - mean_I * mean_p
        
        mean_II = cv2.boxFilter(guide_f * guide_f, -1, (r, r))
        var_I = mean_II - mean_I * mean_I
        
        a = cov_Ip / (var_I + eps)
        b = mean_p - a * mean_I
        
        mean_a = cv2.boxFilter(a, -1, (r, r))
        mean_b = cv2.boxFilter(b, -1, (r, r))
        
        q = mean_a * guide_f + mean_b
        
        # Clamp to 0.0 - 1.0 and scale back to uint8
        q = np.clip(q, 0.0, 1.0)
        return (q * 255).astype(np.uint8)

    @classmethod
    def refine_mask(cls, original_image_path: str, rough_mask: np.ndarray, r: int = 12, eps: float = 1e-4) -> np.ndarray:
        """
        Refines a binary mask against the original guide image.
        """
        logger.info(f"Refining mask using guided filter against {original_image_path}")
        guide_img = cv2.imread(original_image_path)
        if guide_img is None:
            logger.error("Could not load guidance image for edge refinement. Returning rough mask.")
            return rough_mask
            
        return cls.guided_filter(guide_img, rough_mask, r, eps)
