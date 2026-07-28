import os
import cv2
import numpy as np
import time
from typing import Tuple

from app.models.scene import Scene
from app.render.render_models import RenderConfiguration, RenderMetadata, RenderLayer
from app.render.texture_processor import TextureProcessor
from app.render.pattern_engine import PatternEngine
from app.services.storage import to_static_url, resolve_local_path

from app.vision.lighting import LightingEstimator
from app.vision.shadow import ShadowPreserver
from app.vision.reflection import ReflectionRecovery

class Renderer:
    """
    Phase 5 Texture Mapping Engine.
    Combines Textures, Pattern Engine, Geometry (Homography), and Clipping.
    """
    def __init__(self):
        self.px_per_mm_scale = 1.0 # Will be updated dynamically based on geometry if needed
        
    def _calculate_bev_bounds(self, H: np.ndarray, h: int, w: int) -> Tuple[int, int]:
        """
        Estimate the size of the BEV canvas needed to cover the warped perspective image.
        """
        # Corners of the original image
        corners = np.array([
            [0, 0],
            [w, 0],
            [w, h],
            [0, h]
        ], dtype=np.float32)
        
        # Warp corners using H to find BEV bounds
        warped_corners = cv2.perspectiveTransform(np.array([corners]), H)[0]
        
        min_x = np.min(warped_corners[:, 0])
        max_x = np.max(warped_corners[:, 0])
        min_y = np.min(warped_corners[:, 1])
        max_y = np.max(warped_corners[:, 1])
        
        # The exact BEV canvas size to avoid allocating massively oversized images
        # Fallback to defaults if projection explodes to infinity
        bw = int(max_x - min_x)
        bh = int(max_y - min_y)
        
        if bw <= 0 or bw > 8000: bw = w * 2
        if bh <= 0 or bh > 8000: bh = h * 2
        
        return bw, bh

    async def render_scene(self, scene: Scene, config: RenderConfiguration, base_dir: str) -> RenderLayer:
        start_t = time.time()
        
        output_dir = os.path.join(base_dir, "render")
        os.makedirs(output_dir, exist_ok=True)
        
        # 1. Get original image for dimensions and lighting estimation
        img_path = resolve_local_path(scene.working_image_path)
        img = cv2.imread(img_path)
        h, w = img.shape[:2]
        
        # 2. Get Floor Mask early for shadow/lighting/reflection boundaries
        floor_mask = None
        if scene.ai_results and "floor_mask_path" in scene.ai_results:
            floor_path = resolve_local_path(scene.ai_results["floor_mask_path"])
            floor_mask = cv2.imread(floor_path, cv2.IMREAD_GRAYSCALE)
            
        if floor_mask is None:
            floor_mask = np.ones((h, w), dtype=np.uint8) * 255
            
        if floor_mask.shape[:2] != (h, w):
            floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            
        # 3. Estimate lighting and apply color/exposure transfer to tile texture
        lighting_info = LightingEstimator.estimate_room_lighting(img, floor_mask)
        
        if not config.tile_image_path:
            # Create dummy default texture
            texture = np.ones((600, 600, 3), dtype=np.uint8) * 150
            cv2.rectangle(texture, (0, 0), (600, 600), (100, 100, 100), 2)
        else:
            texture = TextureProcessor.load_and_normalize_texture(config.tile_image_path)
            
        # Apply Room Lighting and exposure to texture
        texture = LightingEstimator.apply_lighting_transfer(texture, lighting_info)
        
        # 4. Extract ambient shadows and specular reflections from original image
        shadow_map = ShadowPreserver.extract_shadow_map(img, floor_mask)
        reflection_layer = ReflectionRecovery.extract_reflection_layer(img, floor_mask)
        
        # 5. Get Geometry Packages for perspective homography
        if not scene.geometry.homography.matrix:
            raise ValueError("No Homography matrix found in Geometry package. Cannot render.")
            
        H = np.array(scene.geometry.homography.matrix)
        H_inv = np.array(scene.geometry.homography.inverse_matrix)
        
        # 6. Generate Pattern BEV
        # Calculate px_per_mm relative to image width for scaling heuristics
        self.px_per_mm_scale = w / 4000.0 
        
        pattern_engine = PatternEngine(config, self.px_per_mm_scale)
        bev_w, bev_h = self._calculate_bev_bounds(H, h, w)
        
        bev_canvas = pattern_engine.generate_bev(texture, bev_w, bev_h)
        
        # Save preview
        cv2.imwrite(os.path.join(output_dir, "bev_pattern_preview.png"), cv2.cvtColor(bev_canvas, cv2.COLOR_RGB2BGR))
        
        # 7. Perspective Warp back into camera space
        try:
            warped = cv2.warpPerspective(bev_canvas, H_inv, (w, h), flags=cv2.INTER_LANCZOS4)
        except Exception:
            # Fallback
            warped = cv2.warpPerspective(bev_canvas, H_inv, (w, h))
            
        # 8. Apply Ambient Shadows
        warped_shadowed = ShadowPreserver.apply_shadows(warped, shadow_map)
        
        # 9. Automatic Material Classification & Specular Reflection recovery
        # Determine gloss factor from scene classification keywords or texture path
        gloss_factor = 0.15 # Default (matte)
        tile_name_lower = (config.tile_image_path or "").lower()
        
        if any(kw in tile_name_lower for kw in ["marble", "polished", "glossy", "gloss", "granite", "ceramic"]):
            gloss_factor = 0.70
        elif any(kw in tile_name_lower for kw in ["porcelain", "stone"]):
            gloss_factor = 0.40
            
        warped_final = ReflectionRecovery.apply_reflections(warped_shadowed, reflection_layer, gloss_factor)
        
        # 10. Edge Refinement & Clipping
        # Blur the mask slightly for clean subpixel anti-aliased boundaries
        smoothed_mask = cv2.GaussianBlur(floor_mask, (5, 5), 0)
        
        # Create final RGBA rendering layer
        b, g, r = cv2.split(warped_final)
        render_layer = cv2.merge((b, g, r, smoothed_mask))
        
        # Save output
        layer_path = os.path.join(output_dir, "final_render_layer.png")
        cv2.imwrite(layer_path, cv2.cvtColor(render_layer, cv2.COLOR_RGBA2BGRA))
        
        metadata = RenderMetadata(
            generation_time_ms=(time.time() - start_t) * 1000,
            bev_resolution=[bev_w, bev_h],
            warped_resolution=[w, h]
        )
        
        return RenderLayer(
            configuration=config,
            metadata=metadata,
            layer_image_path=to_static_url(layer_path),
            layer_mask_path=to_static_url(layer_path) # PNG alpha channel is the mask
        )
