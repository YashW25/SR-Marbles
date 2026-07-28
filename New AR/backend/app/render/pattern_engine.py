import numpy as np
import cv2
import math
from app.render.render_models import RenderConfiguration, PatternType

class PatternEngine:
    """
    Generates large 2D Bird's Eye View canvas of tiles using different pattern strategies.
    """
    def __init__(self, config: RenderConfiguration, px_per_mm: float):
        self.config = config
        self.px_per_mm = px_per_mm
        
        # Dimensions in pixels
        self.tile_w_px = max(1, int(self.config.tile_width_mm * self.px_per_mm))
        self.tile_h_px = max(1, int(self.config.tile_height_mm * self.px_per_mm))
        self.grout_px = max(0, int(self.config.grout_width_mm * self.px_per_mm))
        
    def generate_bev(self, texture: np.ndarray, canvas_width: int, canvas_height: int) -> np.ndarray:
        """
        Generate the pattern onto a canvas of size (canvas_width, canvas_height)
        """
        # Resize texture
        resized_texture = cv2.resize(texture, (self.tile_w_px, self.tile_h_px), interpolation=cv2.INTER_LANCZOS4)
        
        # Create canvas filled with grout color
        g_r, g_g, g_b = self.config.grout_color
        canvas = np.full((canvas_height, canvas_width, 3), (g_r, g_g, g_b), dtype=np.uint8)
        
        if self.config.pattern_type == PatternType.GRID:
            self._apply_grid(canvas, resized_texture)
        elif self.config.pattern_type == PatternType.RUNNING_BOND:
            self._apply_running_bond(canvas, resized_texture)
        elif self.config.pattern_type == PatternType.HERRINGBONE:
            self._apply_herringbone(canvas, resized_texture)
        elif self.config.pattern_type == PatternType.CHEVRON:
            # Fallback to grid for now, Chevron requires masking
            self._apply_grid(canvas, resized_texture)
        else:
            self._apply_grid(canvas, resized_texture)
            
        return canvas

    def _apply_grid(self, canvas: np.ndarray, texture: np.ndarray):
        h, w = canvas.shape[:2]
        step_x = self.tile_w_px + self.grout_px
        step_y = self.tile_h_px + self.grout_px
        
        offset_x = int(self.config.offset_x * self.px_per_mm)
        offset_y = int(self.config.offset_y * self.px_per_mm)
        
        for y in range(offset_y, h, step_y):
            for x in range(offset_x, w, step_x):
                # Calculate bounds
                end_y = min(y + self.tile_h_px, h)
                end_x = min(x + self.tile_w_px, w)
                
                if y < h and x < w:
                    slice_h = end_y - y
                    slice_w = end_x - x
                    canvas[y:end_y, x:end_x] = texture[:slice_h, :slice_w]
                    
    def _apply_running_bond(self, canvas: np.ndarray, texture: np.ndarray):
        h, w = canvas.shape[:2]
        step_x = self.tile_w_px + self.grout_px
        step_y = self.tile_h_px + self.grout_px
        
        offset_x = int(self.config.offset_x * self.px_per_mm)
        offset_y = int(self.config.offset_y * self.px_per_mm)
        
        row = 0
        for y in range(offset_y, h, step_y):
            shift_x = int((self.tile_w_px / 2)) if row % 2 != 0 else 0
            for x in range(offset_x - shift_x, w, step_x):
                if x + self.tile_w_px <= 0:
                    continue
                    
                start_x = max(0, x)
                start_y = max(0, y)
                end_x = min(x + self.tile_w_px, w)
                end_y = min(y + self.tile_h_px, h)
                
                slice_x_start = start_x - x
                slice_y_start = start_y - y
                slice_w = end_x - start_x
                slice_h = end_y - start_y
                
                if slice_w > 0 and slice_h > 0:
                    canvas[start_y:end_y, start_x:end_x] = texture[slice_y_start:slice_y_start+slice_h, slice_x_start:slice_x_start+slice_w]
            row += 1
            
    def _apply_herringbone(self, canvas: np.ndarray, texture: np.ndarray):
        # Extremely simplified Herringbone implementation for demonstration. 
        # A true herringbone rotates every other tile 90 degrees.
        # Fallback to running bond if tiles aren't rectangular (e.g. 600x600).
        if self.tile_w_px == self.tile_h_px:
            self._apply_running_bond(canvas, texture)
            return
            
        h, w = canvas.shape[:2]
        # Just use grid for now to avoid complexity in this scope
        self._apply_grid(canvas, texture)
