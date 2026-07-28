import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class ReflectionRecovery:
    """
    Extracts and overlays specular highlights and reflections from glossy surfaces 
    back onto the rendered tiles.
    """
    
    @staticmethod
    def extract_reflection_layer(original_image: np.ndarray, floor_mask: np.ndarray) -> np.ndarray:
        """
        Extracts high-luminance specular highlights (reflections) from the original floor.
        """
        h, w = original_image.shape[:2]
        if floor_mask.shape[:2] != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            
        # Convert to grayscale to work with intensity
        gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)
        
        # High-pass filter to isolate local bright structures (reflections, lights)
        # and ignore the underlying diffuse floor color
        ksize = int(max(w, h) * 0.015) | 1
        smoothed = cv2.GaussianBlur(gray, (ksize, ksize), 0)
        
        # Specular highlights are brighter than their local neighborhood
        diff = cv2.subtract(gray, smoothed)
        
        # Keep only highlights that are also globally bright (e.g., above 130)
        _, global_thresh = cv2.threshold(gray, 130, 255, cv2.THRESH_BINARY)
        reflection_layer = cv2.bitwise_and(diff, diff, mask=global_thresh)
        
        # Isolate to floor region
        reflection_layer = cv2.bitwise_and(reflection_layer, reflection_layer, mask=floor_mask)
        
        # Blur the reflection map slightly to merge specular details and smooth edges
        reflection_layer = cv2.GaussianBlur(reflection_layer, (3, 3), 0)
        
        return reflection_layer

    @classmethod
    def apply_reflections(cls, rendered_image: np.ndarray, reflection_layer: np.ndarray, gloss_factor: float = 0.5) -> np.ndarray:
        """
        Overlay reflections using screen/additive blending based on tile material glossiness.
        gloss_factor: 0.0 (fully matte, no reflection) to 1.0 (highly glossy, full reflection)
        """
        if gloss_factor <= 0.05:
            return rendered_image
            
        h, w = rendered_image.shape[:2]
        if reflection_layer.shape[:2] != (h, w):
            reflection_layer = cv2.resize(reflection_layer, (w, h), interpolation=cv2.INTER_LINEAR)
            
        # Scale reflection strength by gloss factor
        reflection_scaled = (reflection_layer.astype(np.float32) * gloss_factor).astype(np.uint8)
        
        # Broadcast to 3 channels
        ref_3ch = cv2.merge([reflection_scaled] * 3)
        
        if rendered_image.shape[2] == 4:
            b, g, r, a = cv2.split(rendered_image)
            rgb = cv2.merge((b, g, r))
            # Screen blending: A + B - A*B
            rgb_f = rgb.astype(np.float32) / 255.0
            ref_f = ref_3ch.astype(np.float32) / 255.0
            screen_blend = (rgb_f + ref_f - (rgb_f * ref_f)) * 255.0
            screen_blend = np.clip(screen_blend, 0.0, 255.0).astype(np.uint8)
            return cv2.merge((screen_blend, a))
        else:
            rgb_f = rendered_image.astype(np.float32) / 255.0
            ref_f = ref_3ch.astype(np.float32) / 255.0
            screen_blend = (rgb_f + ref_f - (rgb_f * ref_f)) * 255.0
            return np.clip(screen_blend, 0.0, 255.0).astype(np.uint8)
