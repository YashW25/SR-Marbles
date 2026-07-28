import cv2
import numpy as np
import os
from typing import Tuple
from app.services.storage import resolve_local_path, to_static_url

class LightingEngine:
    """
    Extracts lighting, shadow, and reflection information from the original image.
    Uses classical computer vision techniques on the L (Luminance) channel of the LAB color space.
    """
    
    @staticmethod
    def extract_maps(image_path: str, floor_mask_path: str, base_dir: str) -> Tuple[str, str, str]:
        """
        Extracts Lighting, Shadow, and Reflection maps.
        Returns paths to the saved map images.
        """
        image_path = resolve_local_path(image_path)
        floor_mask_path = resolve_local_path(floor_mask_path)
        
        output_dir = os.path.join(base_dir, "analysis", "lighting")
        os.makedirs(output_dir, exist_ok=True)
        
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read original image at {image_path}")
            
        floor_mask = cv2.imread(floor_mask_path, cv2.IMREAD_GRAYSCALE)
        if floor_mask is None:
            h, w = img.shape[:2]
            floor_mask = np.ones((h, w), dtype=np.uint8) * 255
            
        if floor_mask.shape != img.shape[:2]:
            floor_mask = cv2.resize(floor_mask, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
            
        # 1. Convert to LAB and extract Luminance
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        
        # We only care about the floor region for lighting analysis
        floor_l = cv2.bitwise_and(l_channel, l_channel, mask=floor_mask)
        
        # 2. Extract Lighting Gradient (Global illumination)
        # Heavily blur the L channel to get the overall light falloff, ignoring high frequency details
        lighting_map = cv2.GaussianBlur(floor_l, (101, 101), 0)
        
        # 3. Extract Shadow Map
        # Shadows are regions significantly darker than the local average.
        # We use adaptive thresholding or difference of gaussians.
        blurred = cv2.GaussianBlur(floor_l, (21, 21), 0)
        diff = cv2.subtract(blurred, floor_l)
        
        # diff > 0 means the original pixel was darker than its neighborhood (potential shadow)
        # Normalize diff to 0-255
        shadow_map = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)
        # Apply threshold to isolate stronger shadows and reduce noise
        _, shadow_map = cv2.threshold(shadow_map, 30, 255, cv2.THRESH_TOZERO)
        
        # 4. Extract Reflection Map (Specular Highlights)
        # Reflections are regions significantly brighter than the local average, or just absolute bright spots
        diff_highlights = cv2.subtract(floor_l, blurred)
        reflection_map = cv2.normalize(diff_highlights, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)
        _, reflection_map = cv2.threshold(reflection_map, 40, 255, cv2.THRESH_TOZERO)
        
        # Save Maps
        lighting_map_path = os.path.join(output_dir, "lighting_map.png")
        shadow_map_path = os.path.join(output_dir, "shadow_map.png")
        reflection_map_path = os.path.join(output_dir, "reflection_map.png")
        
        cv2.imwrite(lighting_map_path, lighting_map)
        cv2.imwrite(shadow_map_path, shadow_map)
        cv2.imwrite(reflection_map_path, reflection_map)
        
        return to_static_url(lighting_map_path), to_static_url(shadow_map_path), to_static_url(reflection_map_path)
