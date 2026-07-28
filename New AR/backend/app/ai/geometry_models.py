from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class DepthData(BaseModel):
    depth_map_path: Optional[str] = None
    confidence_map_path: Optional[str] = None
    min_depth: float = 0.0
    max_depth: float = 0.0
    mean_depth: float = 0.0

class PlaneEquation(BaseModel):
    normal_x: float = 0.0
    normal_y: float = 1.0
    normal_z: float = 0.0
    intercept: float = 0.0
    confidence: float = 0.0

class CameraPose(BaseModel):
    pitch_degrees: float = 0.0
    roll_degrees: float = 0.0
    yaw_degrees: float = 0.0
    fov_degrees: float = 60.0
    confidence: float = 0.0

class Point(BaseModel):
    x: float
    y: float

class VanishingPoints(BaseModel):
    vp1: Optional[Point] = None
    vp2: Optional[Point] = None
    horizon_line: Optional[List[float]] = None # [A, B, C] for Ax+By+C=0
    confidence: float = 0.0

class HomographyData(BaseModel):
    matrix: Optional[List[List[float]]] = None
    inverse_matrix: Optional[List[List[float]]] = None
    confidence: float = 0.0

class TilePolygon(BaseModel):
    vertices: List[Point] = Field(default_factory=list)
    safe_area: float = 0.0
    occluded_area: float = 0.0
    confidence: float = 0.0

class ScaleEstimation(BaseModel):
    relative_scale: float = 1.0
    tile_scaling_factor: float = 1.0
    confidence: float = 0.0

class GeometryPackage(BaseModel):
    depth: DepthData = Field(default_factory=DepthData)
    floor_plane: PlaneEquation = Field(default_factory=PlaneEquation)
    camera_pose: CameraPose = Field(default_factory=CameraPose)
    vanishing_points: VanishingPoints = Field(default_factory=VanishingPoints)
    homography: HomographyData = Field(default_factory=HomographyData)
    placement_polygon: TilePolygon = Field(default_factory=TilePolygon)
    scale: ScaleEstimation = Field(default_factory=ScaleEstimation)
    metadata: Dict[str, Any] = Field(default_factory=dict)
