import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class ShadowPreserver:
    """
    Extracts and preserves room shadows (soft and hard) from the original floor region,
    allowing realistic lighting compositing over newly rendered tiles.
    """
    
    @staticmethod
    def extract_shadow_map(original_image: np.ndarray, floor_mask: np.ndarray) -> np.ndarray:
        """
        Extracts a multiplicative shadow map from the original image.
        """
        h, w = original_image.shape[:2]
        if floor_mask.shape[:2] != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            
        # Convert to Lab to isolate luminance (L channel)
        lab = cv2.cvtColor(original_image, cv2.COLOR_BGR2Lab)
        l_channel, a, b = cv2.split(lab)
        
        # Apply a large bilateral/Gaussian filter to remove high-frequency floor textures (like wood grains, grout)
        # while keeping low-frequency shadow boundaries intact
        ksize = int(max(w, h) * 0.03) | 1 # Heuristic kernel size (~3% of image size, must be odd)
        smoothed_l = cv2.GaussianBlur(l_channel, (ksize, ksize), 0)
        
        # Estimate reference bright floor luminance (90th percentile of unshaded area inside floor mask)
        floor_pixels = smoothed_l[floor_mask > 0]
        if len(floor_pixels) == 0:
            return np.ones((h, w), dtype=np.float32)
            
        ref_luminance = np.percentile(floor_pixels, 85)
        if ref_luminance <= 0:
            ref_luminance = 127.0
            
        # Calculate relative shadow intensity: 1.0 = no shadow, <1.0 = shadowed
        shadow_map = smoothed_l.astype(np.float32) / float(ref_luminance)
        
        # Clamp to reasonable limits to avoid rendering pitching black or bleaching white
        shadow_map = np.clip(shadow_map, 0.15, 1.0)
        
        # For non-floor regions, set to 1.0 (no change)
        shadow_map[floor_mask == 0] = 1.0
        
        return shadow_map

    @classmethod
    def apply_shadows(cls, rendered_image: np.ndarray, shadow_map: np.ndarray) -> np.ndarray:
        """
        Blends the shadow map back onto the rendered tiles.
        rendered_image: BGR or BGRA numpy array
        shadow_map: Single channel float32 multiplier map (0.0 to 1.0)
        """
        h, w = rendered_image.shape[:2]
        if shadow_map.shape[:2] != (h, w):
            shadow_map = cv2.resize(shadow_map, (w, h), interpolation=cv2.INTER_LINEAR)
            
        # Broadcast shadow map to 3 channels
        shadow_3ch = np.stack([shadow_map] * 3, axis=2)
        
        if rendered_image.shape[2] == 4:
            b, g, r, a = cv2.split(rendered_image)
            rgb = cv2.merge((b, g, r))
            # Multiply shadows
            shadowed_rgb = (rgb.astype(np.float32) * shadow_3ch).astype(np.uint8)
            return cv2.merge((shadowed_rgb, a))
        else:
            return (rendered_image.astype(np.float32) * shadow_3ch).astype(np.uint8)
