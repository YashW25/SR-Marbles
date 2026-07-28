import os
import cv2
import numpy as np
import time

from app.models.scene import Scene
from app.render.composite_models import CompositeConfiguration, CompositeMetadata, CompositeLayer
from app.render.lighting_engine import LightingEngine
from app.render.material_engine import MaterialEngine
from app.services.storage import resolve_local_path, to_static_url

class Compositor:
    """
    Photorealistic Rendering Engine.
    Takes the raw RenderLayer and composites lighting, shadows, reflections, and furniture over it.
    """
    
    def __init__(self):
        self.lighting_engine = LightingEngine()
        self.material_engine = MaterialEngine()
        
    async def generate_photorealistic_render(self, scene: Scene, config: CompositeConfiguration, base_dir: str) -> CompositeLayer:
        start_t = time.time()
        
        output_dir = os.path.join(base_dir, "render")
        os.makedirs(output_dir, exist_ok=True)
        
        # Ensure we have a RenderLayer
        if not scene.render_results.layer_image_path:
            raise ValueError("No RenderLayer found. Must generate tile mapping first.")
            
        original_img_path = resolve_local_path(scene.working_image_path)
        original_img = cv2.imread(original_img_path)
        
        floor_mask_path = resolve_local_path(scene.ai_results.get("floor_mask_path", ""))
        
        # 1. Extract Lighting, Shadows, Reflections
        lighting_map_url, shadow_map_url, reflection_map_url = self.lighting_engine.extract_maps(
            scene.working_image_path,
            scene.ai_results.get("floor_mask_path", ""),
            base_dir
        )
        
        # 2. Load Raw Render Layer
        render_layer_path = resolve_local_path(scene.render_results.layer_image_path)
        render_img = cv2.imread(render_layer_path, cv2.IMREAD_UNCHANGED)
        
        if render_img.shape[2] == 3:
            # Add alpha channel if missing
            render_img = cv2.cvtColor(render_img, cv2.COLOR_BGR2BGRA)
            
        # 3. Apply Color Match
        if config.color_match_strength > 0:
            render_img = self.material_engine.apply_color_match(render_img, lighting_map_url)
            
        # 4. Apply Shadows and Reflections
        shadow_map = cv2.imread(resolve_local_path(shadow_map_url), cv2.IMREAD_GRAYSCALE)
        reflection_map = cv2.imread(resolve_local_path(reflection_map_url), cv2.IMREAD_GRAYSCALE)
        
        # Multi-Resolution Scaling Fix
        target_h, target_w = render_img.shape[:2]
        if original_img.shape[:2] != (target_h, target_w):
            original_img = cv2.resize(original_img, (target_w, target_h), interpolation=cv2.INTER_AREA)
        if shadow_map.shape[:2] != (target_h, target_w):
            shadow_map = cv2.resize(shadow_map, (target_w, target_h), interpolation=cv2.INTER_AREA)
        if reflection_map.shape[:2] != (target_h, target_w):
            reflection_map = cv2.resize(reflection_map, (target_w, target_h), interpolation=cv2.INTER_AREA)
        
        # Ensure they are 2D (w, h) and not (w, h, 1)
        if len(shadow_map.shape) > 2:
            shadow_map = shadow_map.squeeze()
        if len(reflection_map.shape) > 2:
            reflection_map = reflection_map.squeeze()
            
        weights = self.material_engine.get_material_weights(config.material_profile)
        
        # Prepare composite canvas (copy of original image to restore background)
        final_img = original_img.copy()
        
        # We only want to modify pixels where the render_img has alpha > 0 (the floor)
        alpha = render_img[:, :, 3] / 255.0
        
        for c in range(3):
            # Base Tile Color
            tile_channel = render_img[:, :, c].astype(np.float32)
            
            # Multiply Shadows
            shadow_intensity = 1.0 - ((shadow_map / 255.0) * weights["shadow"] * config.shadow_intensity)
            tile_channel = tile_channel * shadow_intensity
            
            # Screen Reflections
            refl_intensity = (reflection_map / 255.0) * weights["reflection"] * config.reflection_intensity
            # Screen blend formula: 1 - (1-a)*(1-b)
            tile_channel = 255.0 - ((255.0 - tile_channel) * (1.0 - refl_intensity))
            
            # Clip
            tile_channel = np.clip(tile_channel, 0, 255)
            
            # Blend into final image using render_img's alpha (clipped to floor bounds)
            # This implicitly handles Furniture Restoration since the Phase 3 floor_mask 
            # (which was used as alpha in Phase 5) already excludes furniture!
            final_img[:, :, c] = (tile_channel * alpha) + (final_img[:, :, c] * (1.0 - alpha))
            
        # Edge Blending (Optional refinement, but handled mostly by alpha blur in Phase 5)
        
        final_composite_path = os.path.join(output_dir, "photorealistic_render.png")
        cv2.imwrite(final_composite_path, final_img)
        
        metadata = CompositeMetadata(
            generation_time_ms=(time.time() - start_t) * 1000,
            lighting_extracted=True,
            shadows_extracted=True,
            reflections_extracted=True
        )
        
        return CompositeLayer(
            configuration=config,
            metadata=metadata,
            final_image_path=to_static_url(final_composite_path),
            lighting_map_path=to_static_url(lighting_map_url),
            shadow_map_path=to_static_url(shadow_map_url),
            reflection_map_path=to_static_url(reflection_map_url)
        )
