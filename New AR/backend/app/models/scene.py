from enum import Enum
from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import uuid
from app.ai.geometry_models import GeometryPackage
from app.render.render_models import RenderLayer
from app.render.composite_models import CompositeLayer

class SceneState(str, Enum):
    UPLOADED = "UPLOADED"
    VALIDATED = "VALIDATED"
    METADATA_READY = "METADATA_READY"
    PREPROCESSED = "PREPROCESSED"
    CACHED = "CACHED"
    AI_READY = "AI_READY"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INTERRUPTED = "INTERRUPTED"

class BenchmarkData(BaseModel):
    upload_time_ms: Optional[float] = None
    validation_time_ms: Optional[float] = None
    metadata_time_ms: Optional[float] = None
    preprocessing_time_ms: Optional[float] = None
    cache_lookup_time_ms: Optional[float] = None
    total_processing_time_ms: Optional[float] = None
    memory_usage_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    ai_metrics: Dict[str, Any] = Field(default_factory=dict)

class ProcessingEvent(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    state: SceneState
    message: str = ""

class SceneMetadata(BaseModel):
    width: Optional[int] = None
    height: Optional[int] = None
    resolution: Optional[int] = None
    file_size_bytes: Optional[int] = None
    mime_type: Optional[str] = None
    sha256_hash: Optional[str] = None
    exif: Dict[str, Any] = Field(default_factory=dict)
    camera_orientation: Optional[int] = None
    brightness: Optional[float] = None
    color_histogram: Optional[Dict[str, List[float]]] = None
    average_luminance: Optional[float] = None

class Scene(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow)
    original_image_path: str = ""
    working_image_path: str = ""
    status: SceneState = SceneState.UPLOADED
    
    metadata: SceneMetadata = Field(default_factory=SceneMetadata)
    benchmarks: BenchmarkData = Field(default_factory=BenchmarkData)
    
    ai_results: Dict[str, Any] = Field(default_factory=dict)
    
    geometry: GeometryPackage = Field(default_factory=GeometryPackage)
    
    render_results: RenderLayer = Field(default_factory=RenderLayer)
    
    composite_results: CompositeLayer = Field(default_factory=CompositeLayer)
    
    render_hashes: Dict[str, str] = Field(default_factory=dict)
    history: List[Dict[str, Any]] = Field(default_factory=list)
    current_history_index: int = -1
    
    error_history: List[str] = Field(default_factory=list)
    processing_history: List[ProcessingEvent] = Field(default_factory=list)
    
    def transition_state(self, new_state: SceneState, message: str = ""):
        """Transitions the scene to a new state and logs it."""
        self.status = new_state
        self.processing_history.append(ProcessingEvent(state=new_state, message=message))
        
    def add_error(self, error: str):
        self.error_history.append(error)
        self.transition_state(SceneState.FAILED, message=error)
