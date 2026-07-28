import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)

class LightingEstimator:
    """
    Estimates room color temperature, white balance, and exposure metrics,
    and applies them to the tile texture to match the room's native illumination.
    """
    
    @staticmethod
    def estimate_room_lighting(original_image: np.ndarray, floor_mask: np.ndarray) -> dict:
        """
        Estimates the room's lighting color cast (white balance) and exposure.
        """
        h, w = original_image.shape[:2]
        if floor_mask.shape[:2] != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            
        # 1. Estimate color temperature (light color cast) using Gray World Assumption inside floor
        floor_pixels = original_image[floor_mask > 0]
        if len(floor_pixels) == 0:
            return {"color_cast": np.array([1.0, 1.0, 1.0]), "brightness_multiplier": 1.0}
            
        mean_bgr = np.mean(floor_pixels, axis=0)
        # Target gray is the average of B, G, R averages
        mean_gray = np.mean(mean_bgr)
        
        # Color cast multiplier to normalize/match white balance
        # If mean_gray is 0, default to 1.0
        if mean_gray <= 0:
            color_cast = np.array([1.0, 1.0, 1.0])
        else:
            color_cast = mean_bgr / mean_gray
            
        # Limit the intensity of color cast adjustments to avoid extreme tinting
        color_cast = np.clip(color_cast, 0.7, 1.3)
        
        # 2. Estimate overall exposure / brightness factor
        # Compare mean floor luminance against a standard gray/exposure level (127.0)
        # Using Y channel of YCrCb
        ycrcb = cv2.cvtColor(original_image, cv2.COLOR_BGR2YCrCb)
        y_channel = ycrcb[:, :, 0]
        mean_y = np.mean(y_channel[floor_mask > 0])
        
        # Relative exposure factor
        exposure_factor = mean_y / 127.0
        exposure_factor = np.clip(exposure_factor, 0.5, 1.8)
        
        logger.info(f"Estimated Room Lighting - Color Cast (BGR): {color_cast}, Exposure: {exposure_factor:.2f}")
        return {
            "color_cast": color_cast,
            "exposure_factor": exposure_factor
        }

    @classmethod
    def apply_lighting_transfer(cls, texture: np.ndarray, lighting_info: dict) -> np.ndarray:
        """
        Applies color cast (white balance) and exposure adjustments to the tile texture.
        """
        color_cast = lighting_info.get("color_cast", np.array([1.0, 1.0, 1.0]))
        exposure_factor = lighting_info.get("exposure_factor", 1.0)
        
        # Apply color cast (BGR channels multiplication)
        texture_f = texture.astype(np.float32)
        
        # Multiply each channel by its cast and scale by exposure
        texture_f[:, :, 0] *= (color_cast[0] * exposure_factor) # Blue
        texture_f[:, :, 1] *= (color_cast[1] * exposure_factor) # Green
        texture_f[:, :, 2] *= (color_cast[2] * exposure_factor) # Red
        
        # Clamp to 0.0 - 255.0 and convert back to uint8
        texture_lit = np.clip(texture_f, 0, 255).astype(np.uint8)
        return texture_lit
