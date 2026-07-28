import hashlib
import json
import os
import cv2
import numpy as np
import time
import logging

from app.models.scene import Scene
from app.services.storage import resolve_local_path, to_static_url

logger = logging.getLogger(__name__)
from app.render.render_models import RenderConfiguration, Resolution
from app.render.composite_models import CompositeConfiguration
from app.render.renderer import Renderer
from app.render.compositor import Compositor
from app.render.cache_models import RenderStateHash
from app.render.pattern_engine import PatternEngine
from app.render.texture_processor import TextureProcessor

class DependencyGraphEngine:
    def __init__(self):
        self.renderer = Renderer()
        self.compositor = Compositor()
        
    def _hash(self, *args) -> str:
        h = hashlib.md5()
        for arg in args:
            h.update(str(arg).encode('utf-8'))
        return h.hexdigest()
        
    def compute_hashes(self, r_config: RenderConfiguration, c_config: CompositeConfiguration) -> RenderStateHash:
        # Node 1: Texture
        t_hash = self._hash(r_config.tile_image_path)
        
        # Node 2: Pattern BEV
        p_hash = self._hash(t_hash, r_config.tile_width_mm, r_config.tile_height_mm, 
                            r_config.pattern_type.value, r_config.grout_width_mm, 
                            r_config.grout_color, r_config.offset_x, r_config.offset_y)
                            
        # Node 3: Warp Perspective
        w_hash = self._hash(p_hash, r_config.rotation_deg) # Rotation affects warp/BEV slightly, assuming pattern engine handles it
        
        # Node 4: Composite
        c_hash = self._hash(w_hash, c_config.material_profile.value, 
                            c_config.shadow_intensity, c_config.reflection_intensity, 
                            c_config.color_match_strength)
                            
        return RenderStateHash(
            texture_hash=t_hash,
            pattern_hash=p_hash,
            warp_hash=w_hash,
            composite_hash=c_hash
        )
        
    async def execute_incremental_render(self, scene: Scene, r_config: RenderConfiguration, c_config: CompositeConfiguration, base_dir: str):
        new_hashes = self.compute_hashes(r_config, c_config)
        old_hashes = scene.render_hashes
        
        output_dir = os.path.join(base_dir, "render")
        os.makedirs(output_dir, exist_ok=True)
        
        orig_img_url = scene.original_image_path
        abs_path = resolve_local_path(orig_img_url)
        
        logger.info(f"Original image path: {orig_img_url}")
        logger.info(f"Absolute path: {abs_path}")
        logger.info(f"Path exists: {os.path.exists(abs_path)}")
        
        if not abs_path or not os.path.exists(abs_path) or os.path.getsize(abs_path) == 0:
            raise RuntimeError(f"Failed to load image: {abs_path}")
            
        img = cv2.imread(abs_path)
        if img is None:
            raise RuntimeError(f"Failed to load image: {abs_path}")
            
        logger.info(f"Image shape: {img.shape}")
        h_orig, w_orig = img.shape[:2]
        
        # Determine scale factor based on resolution
        scale_factor = 1.0
        if r_config.resolution == Resolution.PREVIEW:
            # Target width ~ 800px
            scale_factor = min(1.0, 800.0 / w_orig)
        elif r_config.resolution == Resolution.HD:
            # Target width ~ 1920px
            scale_factor = min(1.0, 1920.0 / w_orig)
            
        if scale_factor != 1.0:
            w = int(w_orig * scale_factor)
            h = int(h_orig * scale_factor)
            img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
        else:
            h, w = h_orig, w_orig
            
        logger.info("✓ Normalize")
        
        if not scene.geometry.homography.matrix:
            H = np.eye(3, dtype=np.float32)
            H_inv = np.eye(3, dtype=np.float32)
            logger.info("✓ Homography (Fallback Identity)")
        else:
            H = np.array(scene.geometry.homography.matrix, dtype=np.float32)
            if len(H.shape) == 1: H = H.reshape(3, 3)
            H_inv = np.array(scene.geometry.homography.inverse_matrix, dtype=np.float32)
            if len(H_inv.shape) == 1: H_inv = H_inv.reshape(3, 3)
        
        if scale_factor != 1.0:
            S = np.array([
                [scale_factor, 0, 0],
                [0, scale_factor, 0],
                [0, 0, 1]
            ], dtype=np.float32)
            S_inv = np.array([
                [1.0/scale_factor, 0, 0],
                [0, 1.0/scale_factor, 0],
                [0, 0, 1]
            ], dtype=np.float32)
            
            # H transforms from scaled image to BEV
            H = S @ H @ S_inv
            H_inv = S @ H_inv @ S_inv
            
        # Update output paths to be resolution specific to avoid cache collisions
        res_suffix = f"_{r_config.resolution.value}"
        
        # Path caching
        bev_path = os.path.join(output_dir, f"bev_pattern_preview{res_suffix}.png")
        warped_path = os.path.join(output_dir, f"final_render_layer{res_suffix}.png")
        
        # We need to manually orchestrate the steps here since Renderer was monolithic.
        # Node 2: Pattern BEV
        if new_hashes.pattern_hash != old_hashes.get("pattern_hash") or not os.path.exists(bev_path):
            if not r_config.tile_image_path:
                texture = np.ones((600, 600, 3), dtype=np.uint8) * 150
                cv2.rectangle(texture, (0, 0), (600, 600), (100, 100, 100), 2)
                logger.info("✓ Texture Loaded (Fallback Solid Color)")
            else:
                tex_path = resolve_local_path(r_config.tile_image_path)
                logger.info(f"Tile filename: {r_config.tile_image_path}")
                logger.info(f"Absolute texture path: {tex_path}")
                logger.info(f"Exists: {os.path.exists(tex_path)}")
                
                if not os.path.exists(tex_path) or os.path.getsize(tex_path) == 0:
                    raise RuntimeError(f"Failed to load texture: {tex_path}")
                texture = TextureProcessor.load_and_normalize_texture(tex_path)
                logger.info("✓ Texture Loaded")
                
            self.renderer.px_per_mm_scale = w / 4000.0 
            pattern_engine = PatternEngine(r_config, self.renderer.px_per_mm_scale)
            bev_w, bev_h = self.renderer._calculate_bev_bounds(H, h, w)
            bev_canvas = pattern_engine.generate_bev(texture, bev_w, bev_h)
            cv2.imwrite(bev_path, cv2.cvtColor(bev_canvas, cv2.COLOR_RGB2BGR))
            
        # Node 3: Warp Perspective
        if new_hashes.warp_hash != old_hashes.get("warp_hash") or not os.path.exists(warped_path):
            bev_canvas = cv2.imread(bev_path)
            bev_canvas = cv2.cvtColor(bev_canvas, cv2.COLOR_BGR2RGB)
            try:
                warped = cv2.warpPerspective(bev_canvas, H_inv, (w, h), flags=cv2.INTER_LANCZOS4)
            except Exception:
                warped = cv2.warpPerspective(bev_canvas, H_inv, (w, h))
                
            floor_mask = None
            if scene.ai_results and "floor_mask_path" in scene.ai_results:
                f_path = resolve_local_path(scene.ai_results["floor_mask_path"])
                if os.path.exists(f_path) and os.path.getsize(f_path) > 0:
                    floor_mask = cv2.imread(f_path, cv2.IMREAD_GRAYSCALE)
                    if floor_mask is None:
                        raise RuntimeError(f"Failed to load floor mask: {f_path}")
                    logger.info("✓ Floor Detection (Loaded from Cache)")
                
            if floor_mask is None:
                from app.core.exceptions import DomainException
                logger.error("Floor Detection Failed: No mask generated by AI.")
                raise DomainException("FLOOR_NOT_FOUND", "Floor not detected in image. Ensure the room has a visible floor.")
            
                
            if floor_mask.shape != (h, w):
                floor_mask = cv2.resize(floor_mask, (w, h), interpolation=cv2.INTER_NEAREST)
            logger.info("✓ Floor Mask")
                
            smoothed_mask = cv2.GaussianBlur(floor_mask, (5, 5), 0)
            b, g, r = cv2.split(warped)
            render_layer = cv2.merge((b, g, r, smoothed_mask))
            cv2.imwrite(warped_path, cv2.cvtColor(render_layer, cv2.COLOR_RGBA2BGRA))
            
            # Update Scene RenderLayer
            scene.render_results.layer_image_path = to_static_url(warped_path)
            scene.render_results.layer_mask_path = to_static_url(warped_path)
            scene.render_results.configuration = r_config
            
        # Node 4: Composite
        logger.info("✓ Lighting") # Lighting runs implicitly inside compositor in this architecture
        if new_hashes.composite_hash != old_hashes.get("composite_hash"):
            composite_layer = await self.compositor.generate_photorealistic_render(scene, c_config, base_dir)
            scene.composite_results = composite_layer
            logger.info("✓ Composite")
        scene.render_hashes = new_hashes.model_dump()
