from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from enum import Enum

class PatternType(str, Enum):
    GRID = "grid"
    RUNNING_BOND = "running_bond"
    HERRINGBONE = "herringbone"
    CHEVRON = "chevron"

class Resolution(str, Enum):
    PREVIEW = "preview"
    HD = "hd"
    UHD = "uhd"

class RenderConfiguration(BaseModel):
    tile_image_path: Optional[str] = None
    tile_width_mm: float = 600.0
    tile_height_mm: float = 600.0
    pattern_type: PatternType = PatternType.GRID
    grout_width_mm: float = 2.0
    grout_color: List[int] = Field(default_factory=lambda: [200, 200, 200]) # RGB
    rotation_deg: float = 0.0
    offset_x: float = 0.0
    offset_y: float = 0.0
    resolution: Resolution = Resolution.HD

class RenderMetadata(BaseModel):
    generation_time_ms: float = 0.0
    bev_resolution: List[int] = Field(default_factory=list) # [w, h]
    warped_resolution: List[int] = Field(default_factory=list) # [w, h]

class RenderLayer(BaseModel):
    configuration: RenderConfiguration = Field(default_factory=RenderConfiguration)
    metadata: RenderMetadata = Field(default_factory=RenderMetadata)
    layer_image_path: Optional[str] = None
    layer_mask_path: Optional[str] = None
