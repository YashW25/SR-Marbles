from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from enum import Enum

class MaterialProfile(str, Enum):
    GLOSSY_CERAMIC = "glossy_ceramic"
    MATT_CERAMIC = "matt_ceramic"
    POLISHED_MARBLE = "polished_marble"
    NATURAL_STONE = "natural_stone"
    WOOD = "wood"
    CONCRETE = "concrete"

class CompositeConfiguration(BaseModel):
    material_profile: MaterialProfile = MaterialProfile.GLOSSY_CERAMIC
    ambient_occlusion_strength: float = 1.0
    color_match_strength: float = 1.0
    shadow_intensity: float = 1.0
    reflection_intensity: float = 1.0

class CompositeMetadata(BaseModel):
    generation_time_ms: float = 0.0
    lighting_extracted: bool = False
    shadows_extracted: bool = False
    reflections_extracted: bool = False

class CompositeLayer(BaseModel):
    configuration: CompositeConfiguration = Field(default_factory=CompositeConfiguration)
    metadata: CompositeMetadata = Field(default_factory=CompositeMetadata)
    final_image_path: Optional[str] = None
    lighting_map_path: Optional[str] = None
    shadow_map_path: Optional[str] = None
    reflection_map_path: Optional[str] = None
