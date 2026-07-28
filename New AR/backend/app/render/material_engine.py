import cv2
import numpy as np
from app.render.composite_models import MaterialProfile
from app.services.storage import resolve_local_path

class MaterialEngine:
    """
    Handles Color Matching of rendered tiles to original room exposure and applies Material Profiles.
    """
    
    @staticmethod
    def apply_color_match(render_img: np.ndarray, lighting_map_path: str) -> np.ndarray:
        """
        Adjusts the overall exposure of the render_img based on the lighting map.
        Uses LAB color space transfer.
        """
        path = resolve_local_path(lighting_map_path)
        lighting_map = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
        
        if lighting_map is None:
            return render_img
            
        h, w = render_img.shape[:2]
        if lighting_map.shape != (h, w):
            lighting_map = cv2.resize(lighting_map, (w, h), interpolation=cv2.INTER_LINEAR)
            
        # Convert render_img (BGRA) to BGR for color matching
        alpha_channel = render_img[:, :, 3] if render_img.shape[2] == 4 else None
        bgr = render_img[:, :, :3]
        
        lab_render = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab_render)
        
        # We blend the lighting map into the L channel of the render
        # Mean shift
        mean_light = np.mean(lighting_map[lighting_map > 0])
        if np.isnan(mean_light): mean_light = 127
        
        mean_l = np.mean(l[alpha_channel > 0] if alpha_channel is not None else l)
        if np.isnan(mean_l): mean_l = 127
        
        diff = mean_light - mean_l
        
        l_adjusted = cv2.add(l, int(diff * 0.5)) # Weight color match strength
        
        matched_lab = cv2.merge((l_adjusted, a, b))
        matched_bgr = cv2.cvtColor(matched_lab, cv2.COLOR_LAB2BGR)
        
        if alpha_channel is not None:
            return cv2.merge((matched_bgr[:, :, 0], matched_bgr[:, :, 1], matched_bgr[:, :, 2], alpha_channel))
        return matched_bgr

    @staticmethod
    def get_material_weights(profile: MaterialProfile) -> dict:
        """
        Returns blending weights for shadows, reflections, and gloss based on material.
        """
        if profile == MaterialProfile.GLOSSY_CERAMIC:
            return {"shadow": 0.8, "reflection": 1.0, "ambient": 1.0}
        elif profile == MaterialProfile.MATT_CERAMIC:
            return {"shadow": 1.0, "reflection": 0.1, "ambient": 1.0}
        elif profile == MaterialProfile.POLISHED_MARBLE:
            return {"shadow": 0.7, "reflection": 1.2, "ambient": 0.9}
        elif profile == MaterialProfile.WOOD:
            return {"shadow": 1.0, "reflection": 0.3, "ambient": 1.0}
        else:
            return {"shadow": 1.0, "reflection": 0.5, "ambient": 1.0}
