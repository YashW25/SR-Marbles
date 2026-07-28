from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class Point(BaseModel):
    x: float
    y: float

class BoundingBox(BaseModel):
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    
class ObjectInstance(BaseModel):
    id: str
    label: str
    confidence: float
    area: float
    bbox: BoundingBox
    polygon: List[Point] = Field(default_factory=list)
    mask_path: Optional[str] = None
    is_occluder: bool = False

class SceneGraphNode(BaseModel):
    id: str
    label: str
    
class SceneGraphEdge(BaseModel):
    source: str
    target: str
    relationship: str
    
class SceneGraph(BaseModel):
    nodes: List[SceneGraphNode] = Field(default_factory=list)
    edges: List[SceneGraphEdge] = Field(default_factory=list)

class AnalysisResult(BaseModel):
    classification: Dict[str, float] = Field(default_factory=dict)
    instances: List[ObjectInstance] = Field(default_factory=list)
    scene_graph: SceneGraph = Field(default_factory=SceneGraph)
    walkable_area_ratio: float = 0.0
    floor_mask_path: Optional[str] = None
    wall_mask_path: Optional[str] = None
    ceiling_mask_path: Optional[str] = None
